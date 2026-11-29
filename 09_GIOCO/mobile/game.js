/* CasardiGameMobile — Versione mobile (touch) della esplorazione in prima persona.
 *
 * Controlli:
 * - Joystick sinistro: muovi avanti/indietro/sinistra/destra
 * - Area destra: trascina per guardare attorno
 * - Pulsante "A" (azione): apri/chiudi oggetto selezionato
 * - Tappare su un oggetto: seleziona e mostra pannello info
 *
 * Caricamento: progress bar + timeout 10 secondi.
 */

import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';

function CasardiGameMobile() {
  this.renderer = null;
  this.scene = null;
  this.camera = null;
  this.controls = null;
  this.clock = new THREE.Clock();

  this.mixer = null;
  this.activeActions = {};

  this.raycaster = new THREE.Raycaster();

  this.glb = null;
  this.gameData = null;

  this.selectedInstance = null;

  // Movimento touch
  this.move = { forward: 0, strafe: 0 };
  this.joystick = { active: false, cx: 0, cy: 0, dx: 0, dy: 0, radius: 55 };
  this.look = { active: false, startX: 0, startY: 0, yaw: 0, pitch: 0 };

  this.keys = {};

  this.VELOCITY = 7.0;        // m/s (mobile, leggermente più lento per controllo)
  this.RADIUS = 0.28;
  this.EYE = 1.62;
  this.STEP_UP = 0.50;
  this.GRAVITY = 24.0;
  this.jumpVel = 0;

  // Caricamento con timeout 10s
  this.loadStartTime = null;
  this.LOAD_TIMEOUT_MS = 10000;
  this.loaded = false;

  this.dom = {
    canvas: document.getElementById('canvas'),
    panel: document.getElementById('panel'),
    panelTitle: document.getElementById('panelTitle'),
    pKind: document.getElementById('pKind'),
    pPos: document.getElementById('pPos'),
    pState: document.getElementById('pState'),
    btnToggle: document.getElementById('btnToggle'),
    btnClose: document.getElementById('btnClose'),
    unlock: document.getElementById('unlock'),
    loading: document.getElementById('loading'),
    status: document.getElementById('status'),
    instructions: document.getElementById('instructions'),
    loadingText: document.getElementById('loading-text'),
    loadingBarFill: document.getElementById('loading-bar-fill'),
    reloadBtn: document.getElementById('reload'),
    joystick: document.getElementById('joystick'),
    joystickKnob: document.getElementById('joystick-knob'),
    lookArea: document.getElementById('look-area'),
    btnAction: document.getElementById('btn-action'),
  };

  // Posizione centro joystick (calcolata al primo tocco)
  this.joystickCenter = { x: 0, y: 0 };
}

// ---------------------------------------------------------------------------
// Inizializzazione
// ---------------------------------------------------------------------------
CasardiGameMobile.prototype.init = function () {
  var self = this;

  // Scene
  this.scene = new THREE.Scene();
  this.scene.background = new THREE.Color(0x87CEEB);
  this.scene.fog = new THREE.FogExp2(0x87CEEB, 0.0015);

  // Camera
  this.camera = new THREE.PerspectiveCamera(65, window.innerWidth / window.innerHeight, 0.1, 500);
  this.camera.position.set(0, this.EYE, 0);

  // Renderer
  this.renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
  this.renderer.setSize(window.innerWidth, window.innerHeight);
  this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  this.renderer.shadowMap.enabled = true;
  this.dom.canvas.appendChild(this.renderer.domElement);

  // Luce
  var hemi = new THREE.HemisphereLight(0xffffff, 0x444444, 0.7);
  this.scene.add(hemi);
  var dir = new THREE.DirectionalLight(0xffffff, 0.9);
  dir.position.set(40, 60, 20);
  dir.castShadow = true;
  dir.shadow.camera.left = -60; dir.shadow.camera.right = 60;
  dir.shadow.camera.top = 60; dir.shadow.camera.bottom = -60;
  dir.shadow.mapSize.width = 2048; dir.shadow.mapSize.height = 2048;
  this.scene.add(dir);

  // Su mobile la rotazione è gestita dal tocco sull'area look;
  // PointerLock non serve.

  // Caricamento asset
  this.loadAssets();

  // Eventi touch — joystick
  this.dom.joystick.addEventListener('touchstart', function (e) { e.preventDefault(); self.onJoyStart(e); }, { passive: false });
  this.dom.joystick.addEventListener('touchmove', function (e) { e.preventDefault(); self.onJoyMove(e); }, { passive: false });
  this.dom.joystick.addEventListener('touchend', function (e) { e.preventDefault(); self.onJoyEnd(e); }, { passive: false });

  // Eventi touch — area look (ruota camera)
  this.dom.lookArea.addEventListener('touchstart', function (e) { e.preventDefault(); self.onLookStart(e); }, { passive: false });
  this.dom.lookArea.addEventListener('touchmove', function (e) { e.preventDefault(); self.onLookMove(e); }, { passive: false });
  this.dom.lookArea.addEventListener('touchend', function (e) { e.preventDefault(); self.onLookEnd(e); }, { passive: false });

  // Pulsante azione (apri/chiudi)
  this.dom.btnAction.addEventListener('touchstart', function (e) { e.preventDefault(); self.onAction(); }, { passive: false });

  // Selezione oggetto con tap sul canvas
  this.dom.canvas.addEventListener('touchstart', function (e) {
    // Ignora se il tocco è sui controlli
    var target = e.target;
    if (target.closest('#controls') || target.closest('#panel') ||
        target.closest('#unlock') || target.closest('#reload') ||
        target.closest('#loading')) return;
    e.preventDefault();
    self.onCanvasTap(e);
  }, { passive: false });

  // Pannello
  this.dom.unlock.addEventListener('click', function () { self.lockPointer(); });
  this.dom.btnToggle.addEventListener('click', function () { self.toggleSelected(); });
  this.dom.btnClose.addEventListener('click', function () { self.closePanel(); });

  window.addEventListener('resize', function () { self.onResize(); });

  // Loop
  var loop = function () { self.update(); requestAnimationFrame(loop); };
  requestAnimationFrame(loop);
};

// ---------------------------------------------------------------------------
// Caricamento asset (timeout 10s)
// ---------------------------------------------------------------------------
CasardiGameMobile.prototype.loadAssets = function () {
  var self = this;
  this.dom.status.textContent = 'Caricamento modello 3D…';
  this.dom.loading.style.display = 'block';
  this.dom.reloadBtn.style.display = 'none';
  this.loadStartTime = Date.now();

  // Draco decoder (il GLB è compresso con Draco)
  var dracoLoader = new DRACOLoader();
  dracoLoader.setDecoderPath('/lib/draco/');

  var loader = new GLTFLoader();
  loader.setDRACOLoader(dracoLoader);
  loader.load(
    '../assets/casardi_sede_centrale.glb',
    function (gltf) {
      self.loaded = true;
      self.glb = gltf.scene;
      self.glb.traverse(function (child) {
        if (child.isMesh) { child.castShadow = true; child.receiveShadow = true; }
      });
      self.scene.add(self.glb);
      self.dom.status.textContent = 'Modello caricato.';
      self.dom.loading.style.display = 'none';
      self.dom.unlock.style.display = 'block';
      self.dom.instructions.style.display = 'block';
      self.loadGameData();
    },
    function (progress) {
      if (progress.total > 0) {
        var pct = Math.round((progress.loaded / progress.total) * 100);
        if (self.dom.loadingBarFill) self.dom.loadingBarFill.style.width = pct + '%';
        if (self.dom.loadingText) self.dom.loadingText.textContent = 'Caricamento modello 3D… ' + pct + '%';
        self.dom.status.textContent = 'Caricamento modello 3D… ' + pct + '%';
      }
    },
    function (err) {
      self.dom.status.textContent = 'Errore caricamento';
      if (self.dom.loadingText) self.dom.loadingText.textContent = 'Errore nel caricamento del modello.';
      if (self.dom.loadingBarFill) self.dom.loadingBarFill.style.background = '#ff6666';
      self.dom.reloadBtn.style.display = 'block';
      console.error(err);
    }
  );

  // Timeout 10 secondi
  setTimeout(function () {
    if (!self.loaded) {
      self.dom.status.textContent = 'Timeout (10 s)';
      if (self.dom.loadingText) self.dom.loadingText.textContent = 'Modello non caricato entro 10 secondi.';
      if (self.dom.loadingBarFill) self.dom.loadingBarFill.style.background = '#ff6666';
      self.dom.reloadBtn.style.display = 'block';
    }
  }, this.LOAD_TIMEOUT_MS);
};

CasardiGameMobile.prototype.loadGameData = function () {
  var self = this;
  fetch('../assets/game_data.json')
    .then(function (r) { return r.json(); })
    .then(function (data) {
      self.gameData = data;
      console.log('CasardiGameMobile: dati gioco caricati', data);
    })
    .catch(function (err) {
      console.error(err);
    });
};

// ---------------------------------------------------------------------------
// Pointer lock (sblocco)
// ---------------------------------------------------------------------------
CasardiGameMobile.prototype.lockPointer = function () {
  this.dom.unlock.style.display = 'none';
  this.dom.instructions.style.display = 'block';
  // Su mobile non usiamo pointer lock vero; la rotazione è gestita dal tocco.
  // Posizioniamo la camera all'inizio dell'esperienza.
  this.camera.position.set(0, this.EYE, -8);
  this.camera.lookAt(0, this.EYE, 0);
};

// ---------------------------------------------------------------------------
// Touch — Joystick (movimento)
// ---------------------------------------------------------------------------
CasardiGameMobile.prototype.onJoyStart = function (e) {
  var touch = e.touches[0];
  var rect = this.dom.joystick.getBoundingClientRect();
  this.joystick.active = true;
  this.joystickCenter.x = rect.left + rect.width / 2;
  this.joystickCenter.y = rect.top + rect.height / 2;
  this.updateJoystick(touch.clientX, touch.clientY);
};

CasardiGameMobile.prototype.onJoyMove = function (e) {
  if (!this.joystick.active) return;
  var touch = e.touches[0];
  this.updateJoystick(touch.clientX, touch.clientY);
};

CasardiGameMobile.prototype.onJoyEnd = function (e) {
  this.joystick.active = false;
  this.move.forward = 0;
  this.move.strafe = 0;
  this.resetJoystickVisual();
};

CasardiGameMobile.prototype.updateJoystick = function (tx, ty) {
  var dx = tx - this.joystickCenter.x;
  var dy = ty - this.joystickCenter.y;
  var dist = Math.sqrt(dx * dx + dy * dy);
  var max = this.joystick.radius;
  if (dist > max) {
    dx = dx / dist * max;
    dy = dy / dist * max;
  }
  // Normalizza in [-1, 1]
  // Nota: su schermo Y va verso il basso, quindi invertiamo dy per il movimento avanti
  this.joystick.dx = dx / max;
  this.joystick.dy = -dy / max;

  // Sposta il knob visualmente
  var kx = this.joystickCenter.x + dx;
  var ky = this.joystickCenter.y + dy;
  this.dom.joystickKnob.style.left = (kx - 22) + 'px';
  this.dom.joystickKnob.style.top = (ky - 22) + 'px';

  // Mappatura: joystick su = avanti, giù = indietro, destra = destra, sinistra = sinistra
  this.move.forward = -this.joystick.dy;
  this.move.strafe = this.joystick.dx;
};

CasardiGameMobile.prototype.resetJoystickVisual = function () {
  this.dom.joystickKnob.style.left = '50%';
  this.dom.joystickKnob.style.top = '50%';
  this.joystick.dx = 0;
  this.joystick.dy = 0;
};

// ---------------------------------------------------------------------------
// Touch — Area look (rotazione camera)
// ---------------------------------------------------------------------------
CasardiGameMobile.prototype.onLookStart = function (e) {
  var touch = e.touches[0];
  this.look.active = true;
  this.look.startX = touch.clientX;
  this.look.startY = touch.clientY;
  this.look.yaw = this.camera.rotation.y;
  this.look.pitch = this.camera.rotation.x;
};

CasardiGameMobile.prototype.onLookMove = function (e) {
  if (!this.look.active) return;
  var touch = e.touches[0];
  var dx = touch.clientX - this.look.startX;
  var dy = touch.clientY - this.look.startY;

  // Sensibilità rotazione
  var sens = 0.004;
  var newYaw = this.look.yaw - dx * sens;
  var newPitch = this.look.pitch - dy * sens;

  // Limita pitch (non guardare oltre il zenit/nadir)
  var maxPitch = Math.PI / 2 - 0.1;
  newPitch = Math.max(-maxPitch, Math.min(maxPitch, newPitch));

  this.camera.rotation.y = newYaw;
  this.camera.rotation.x = newPitch;
  this.camera.rotation.order = 'YXZ';
  this.camera.updateMatrixWorld();
};

CasardiGameMobile.prototype.onLookEnd = function (e) {
  this.look.active = false;
};

// ---------------------------------------------------------------------------
// Pulsante azione
// ---------------------------------------------------------------------------
CasardiGameMobile.prototype.onAction = function () {
  this.toggleSelected();
};

// ---------------------------------------------------------------------------
// Tap su oggetto per selezione
// ---------------------------------------------------------------------------
CasardiGameMobile.prototype.onCanvasTap = function (e) {
  var touch = e.touches[0];
  var rect = this.dom.canvas.getBoundingClientRect();
  var x = ((touch.clientX - rect.left) / rect.width) * 2 - 1;
  var y = -((touch.clientY - rect.top) / rect.height) * 2 + 1;

  this.raycaster.setFromCamera(new THREE.Vector2(x, y), this.camera);
  var hits = this.raycaster.intersectObject(this.scene, true);

  var selected = null;
  for (var i = 0; i < hits.length; i++) {
    var obj = hits[i].object;
    if (!obj || !obj.parent) continue;
    var match = this.findInstanceNear(obj.position);
    if (match) { selected = { instance: match, object: obj, hit: hits[i] }; break; }
  }

  if (selected) {
    this.selectInstance(selected.instance, selected.object, selected.hit);
  } else {
    this.closePanel();
  }
};

// ---------------------------------------------------------------------------
// Selezione e pannello
// ---------------------------------------------------------------------------
CasardiGameMobile.prototype.findInstanceNear = function (pos, maxDist) {
  if (!this.gameData) return null;
  maxDist = maxDist || 3.0;
  var best = null; var bestDist = maxDist;
  var inst = this.gameData.instances;
  for (var i = 0; i < inst.length; i++) {
    var it = inst[i];
    var tx = it.x, ty = it.y, tz = it.z;
    var d = Math.sqrt((tx - pos.x) * (tx - pos.x) + (tz - pos.z) * (tz - pos.z));
    if (d < bestDist) { bestDist = d; best = it; }
  }
  return best;
};

CasardiGameMobile.prototype.selectInstance = function (instance, object, hit) {
  this.selectedInstance = instance;
  var kind = instance.kind || 'static';
  this.dom.panel.style.display = 'block';
  this.dom.panelTitle.textContent = kind.toUpperCase() + ' #' + (instance._id !== undefined ? instance._id : '?');
  this.dom.pKind.textContent = kind;
  this.dom.pPos.textContent = instance.x.toFixed(1) + ', ' + instance.y.toFixed(1) + ', ' + instance.z.toFixed(1);
  this.dom.pState.textContent = (instance.state0 || 0) > 0.05 ? 'aperto' : 'chiuso';
  this.dom.btnToggle.textContent = this.isOpen(instance) ? 'Chiudi' : 'Apri';
};

CasardiGameMobile.prototype.closePanel = function () {
  this.selectedInstance = null;
  this.dom.panel.style.display = 'none';
};

CasardiGameMobile.prototype.isOpen = function (instance) {
  return (instance.state0 || 0) > 0.05;
};

CasardiGameMobile.prototype.toggleSelected = function () {
  if (!this.selectedInstance) return;
  var inst = this.selectedInstance;
  var kind = inst.kind;
  if (kind !== 'door' && kind !== 'dleaf' && kind !== 'sash') return;
  var targetRot = this.isOpen(inst) ? 0.0 : 1.2;
  this.animateInstance(inst, targetRot);
  this.dom.btnToggle.textContent = this.isOpen(inst) ? 'Chiudi' : 'Apri';
};

// ---------------------------------------------------------------------------
// Animazione porte/finestre
// ---------------------------------------------------------------------------
CasardiGameMobile.prototype.animateInstance = function (instance, targetRot) {
  var self = this;
  if (!this.mixer) this.mixer = new THREE.AnimationMixer(this.scene);

  var obj = this.findMeshNear(instance);
  if (!obj) {
    instance.state0 = targetRot;
    this.selectInstance(instance, null, null);
    return;
  }

  var duration = 0.6;
  var frames = 30;
  var times = []; var values = [];
  var startRot = obj.rotation.y;
  for (var f = 0; f <= frames; f++) {
    var t = duration * f / frames;
    var k = f / frames;
    var ease = k < 0.5 ? 2 * k * k : -1 + (4 - 2 * k) * k;
    var rot = startRot + (targetRot - startRot) * ease;
    times.push(t);
    values.push(rot);
  }

  var track = new THREE.NumberKeyframeTrack(obj.uuid + '.rotation.y', times, values);
  var clip = new THREE.AnimationClip('door_' + instance._id, duration, [track]);
  var action = this.mixer.clipAction(clip);
  if (this.activeActions[instance._id]) this.activeActions[instance._id].stop();
  this.activeActions[instance._id] = action;
  action.reset().play();
  instance.state0 = targetRot;
};

CasardiGameMobile.prototype.findMeshNear = function (instance) {
  if (!this.glb) return null;
  var target = new THREE.Vector3(instance.x, instance.z, -instance.y);
  var best = null; var bestDist = 2.0;
  this.glb.traverse(function (child) {
    if (!child.isMesh) return;
    var d = child.position.distanceTo(target);
    if (d < bestDist) { bestDist = d; best = child; }
  });
  return best;
};

// ---------------------------------------------------------------------------
// Collisione e movimento
// ---------------------------------------------------------------------------
CasardiGameMobile.prototype.castDown = function (origin, maxDist) {
  var start = origin.clone(); start.y += 0.2;
  this.raycaster.set(start, new THREE.Vector3(0, -1, 0));
  this.raycaster.far = maxDist;
  var hits = this.raycaster.intersectObject(this.scene, true);
  return hits.length > 0 ? hits[0] : null;
};

CasardiGameMobile.prototype.wouldCollide = function (pos, radius) {
  var dirs = [
    new THREE.Vector3(1, 0, 0),
    new THREE.Vector3(-1, 0, 0),
    new THREE.Vector3(0, 0, 1),
    new THREE.Vector3(0, 0, -1),
    new THREE.Vector3(0, 0, 0),
  ];
  for (var i = 0; i < dirs.length; i++) {
    var rayPos = pos.clone().addScaledVector(dirs[i], radius * 0.9);
    this.raycaster.set(rayPos, dirs[i]);
    this.raycaster.far = radius * 1.1;
    var hits = this.raycaster.intersectObject(this.scene, true);
    for (var h = 0; h < hits.length; h++) {
      if (hits[h].distance < radius * 1.05) return true;
    }
  }
  return false;
};

// ---------------------------------------------------------------------------
// Update
// ---------------------------------------------------------------------------
CasardiGameMobile.prototype.update = function () {
  var dt = Math.min(this.clock.getDelta(), 0.1);

  // Movimento dalla joystick
  if (this.joystick.active || this.move.forward !== 0 || this.move.strafe !== 0) {
    var dir = new THREE.Vector3();
    this.camera.getWorldDirection(dir);
    dir.y = 0; dir.normalize();

    var right = new THREE.Vector3().crossVectors(this.camera.up, dir).normalize();

    var move = new THREE.Vector3();
    if (this.move.forward !== 0) move.addScaledVector(dir, this.move.forward);
    if (this.move.strafe !== 0)  move.addScaledVector(right, this.move.strafe);
    if (move.length() > 0) move.normalize();

    var speed = this.VELOCITY * dt;
    var newPos = this.camera.position.clone().addScaledVector(move, speed);

    if (!this.wouldCollide(newPos, this.RADIUS)) {
      this.camera.position.copy(newPos);
    } else {
      var onlyForward = this.camera.position.clone().addScaledVector(dir, this.move.forward !== 0 ? speed : 0);
      if (!this.wouldCollide(onlyForward, this.RADIUS)) this.camera.position.copy(onlyForward);
      var onlyStrafe = this.camera.position.clone().addScaledVector(right, this.move.strafe !== 0 ? speed : 0);
      if (!this.wouldCollide(onlyStrafe, this.RADIUS)) this.camera.position.copy(onlyStrafe);
    }
  }

  // Aggiorna altezza camera (appoggio al suolo)
  var ground = this.castDown(this.camera.position, this.RADIUS + 0.05);
  if (ground) {
    var targetY = ground.point.y + this.EYE;
    var dy = targetY - this.camera.position.y;
    if (Math.abs(dy) > 0.001) {
      var step = Math.sign(dy) * Math.min(Math.abs(dy), this.STEP_UP + 0.05);
      this.camera.position.y += step;
    }
    this.jumpVel = 0;
  } else {
    this.jumpVel -= this.GRAVITY * dt;
    this.camera.position.y += this.jumpVel * dt;
  }

  // Non sprofondare
  if (this.camera.position.y < 0.2) this.camera.position.y = 0.2;

  // Animazioni
  if (this.mixer) this.mixer.update(dt);

  this.renderer.render(this.scene, this.camera);
};

CasardiGameMobile.prototype.onResize = function () {
  this.camera.aspect = window.innerWidth / window.innerHeight;
  this.camera.updateProjectionMatrix();
  this.renderer.setSize(window.innerWidth, window.innerHeight);
};

// ---------------------------------------------------------------------------
// Loop
// ---------------------------------------------------------------------------
var gameMobile = new CasardiGameMobile();
gameMobile.init();
