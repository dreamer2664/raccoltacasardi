/* CasardiGame — Esperienza in prima persona, Sede Centrale Liceo Casardi (Fase B)
 *
 * Carica il GLB del modello + game_data.json (template, instanze, rampe, stanze).
 * Controlli FPS (PointerLock), movimento con collisione, raycast per selezione
 * oggetti, pannello info e toggle apri/chiudi porte/finestre.
 *
 * Coordinate: il GLB caricato via GLTFLoader è già nello spazio Three.js.
 * I dati di game_data.json sono in coordinate Blender (x,y,z); per posizionare
 * oggetti in Three.js si usa (x, z, -y). rot.y Three = angolo Blender stesso segno.
 */

import * as THREE from 'three';
import { PointerLockControls } from 'three/addons/controls/PointerLockControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';

function CasardiGame() {
  this.renderer = null;
  this.scene = null;
  this.camera = null;
  this.controls = null;
  this.clock = new THREE.Clock();

  this.mixer = null;          // AnimationMixer per porte/finestre
  this.clips = {};            // nome -> AnimationClip
  this.activeActions = {};    // oggetto -> AnimationAction

  this.raycaster = new THREE.Raycaster();
  this.mouse = new THREE.Vector2(0, 0);

  this.glb = null;            // scena caricata
  this.gameData = null;       // game_data.json
  this.instanceMap = null;    // instanceId -> {kind, tpl, ...} per lookup veloce

  this.selectedInstance = null;
  this.move = { forward: 0, strafe: 0 };
  this.keys = {};

  this.VELOCITY = 8.0;        // m/s base (movimento veloce)
  this.SPRINT_VELOCITY = 14.0;// m/s con Shift
  this.RADIUS = 0.28;         // raggio collisione (più piccolo = meno bloccaggi)
  this.EYE = 1.62;            // altezza occhi
  this.STEP_UP = 0.50;        // max gradino superabile
  this.GRAVITY = 24.0;
  this.jumpVel = 0;

  // Caricamento con timeout
  this.loadStartTime = null;
  this.LOAD_TIMEOUT_MS = 10000; // 10 secondi massimo
  this.loaded = false;

  this.dom = {
    canvas: document.getElementById('canvas'),
    panel: document.getElementById('panel'),
    panelTitle: document.getElementById('panelTitle'),
    pKind: document.getElementById('pKind'),
    pPos: document.getElementById('pPos'),
    pState: document.getElementById('pState'),
    pMeta: document.getElementById('pMeta'),
    btnToggle: document.getElementById('btnToggle'),
    btnClose: document.getElementById('btnClose'),
    unlock: document.getElementById('unlock'),
    loading: document.getElementById('loading'),
    status: document.getElementById('status'),
    instructions: document.getElementById('instructions'),
    loadingText: document.getElementById('loading-text'),
    loadingBarFill: document.getElementById('loading-bar-fill'),
    reloadBtn: document.getElementById('reload'),
  };
}

// ---------------------------------------------------------------------------
// Inizializzazione
// ---------------------------------------------------------------------------
CasardiGame.prototype.init = function () {
  var self = this;

  // Scene
  this.scene = new THREE.Scene();
  this.scene.background = new THREE.Color(0x87CEEB);
  this.scene.fog = new THREE.FogExp2(0x87CEEB, 0.0015);

  // Camera
  this.camera = new THREE.PerspectiveCamera(60, window.innerWidth / window.innerHeight, 0.1, 500);
  this.camera.position.set(0, this.EYE, 0);

  // Renderer
  this.renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: "high-performance" });
  this.renderer.setSize(window.innerWidth, window.innerHeight);
  this.renderer.setPixelRatio(1);
  this.renderer.shadowMap.enabled = false;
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

  // Controlli PointerLock
  this.controls = new PointerLockControls(this.camera, document.body);

  this.dom.unlock.addEventListener('click', function () { self.lockPointer(); });
  document.addEventListener('keydown', function (e) { self.onKeyDown(e); });
  document.addEventListener('keyup',   function (e) { self.onKeyUp(e); });
  document.addEventListener('mousedown', function (e) { self.onMouseDown(e); });
  window.addEventListener('resize', function () { self.onResize(); });

  // Carica asset
  this.loadAssets();
};

// ---------------------------------------------------------------------------
// Caricamento asset (GLB + game_data.json)
// ---------------------------------------------------------------------------
CasardiGame.prototype.loadAssets = function () {
  var self = this;
  this.dom.status.textContent = 'Caricamento modello 3D…';
  this.dom.loading.style.display = 'block';
  this.loadStartTime = Date.now();

  var glbPath = 'assets/casardi_sede_centrale.glb';
  var jsonPath = 'assets/game_data.json';

  // Draco decoder (il GLB è compresso con Draco)
  var dracoLoader = new DRACOLoader();
  dracoLoader.setDecoderPath('/lib/draco/');

  var loader = new GLTFLoader();
  loader.setDRACOLoader(dracoLoader);
  loader.load(glbPath, function (gltf) {
    self.loaded = true;
    self.glb = gltf.scene;
    self.glb.traverse(function (child) {
      if (child.isMesh) {
        child.castShadow = true;
        child.receiveShadow = true;
      }
    });
    self.scene.add(self.glb);
    self.dom.status.textContent = 'Modello caricato. Caricamento dati gioco…';
    self.dom.loading.style.display = 'none';
    self.dom.reloadBtn.style.display = 'none';
    self.loadGameData();
  }, function (progress) {
    // Progress bar durante il caricamento
    if (progress.total > 0) {
      var pct = Math.round((progress.loaded / progress.total) * 100);
      if (self.dom.loadingBarFill) self.dom.loadingBarFill.style.width = pct + '%';
      if (self.dom.loadingText) self.dom.loadingText.textContent = 'Caricamento modello 3D… ' + pct + '%';
      self.dom.status.textContent = 'Caricamento modello 3D… ' + pct + '%';
    }
  }, function (err) {
    self.dom.status.textContent = 'Errore caricamento GLB';
    if (self.dom.loadingText) self.dom.loadingText.textContent = 'Errore nel caricamento del modello.';
    if (self.dom.loadingBarFill) self.dom.loadingBarFill.style.background = '#ff6666';
    self.dom.reloadBtn.style.display = 'block';
    console.error(err);
  });

  // Timeout: se dopo 10 secondi non è caricato, mostra errore
  setTimeout(function () {
    if (!self.loaded) {
      self.dom.status.textContent = 'Caricamento scaduto (10 s)';
      if (self.dom.loadingText) self.dom.loadingText.textContent = 'Timeout: modello non caricato entro 10 secondi.';
      if (self.dom.loadingBarFill) self.dom.loadingBarFill.style.background = '#ff6666';
      self.dom.reloadBtn.style.display = 'block';
    }
  }, this.LOAD_TIMEOUT_MS);
};

CasardiGame.prototype.loadGameData = function () {
  var self = this;
  fetch('assets/game_data.json')
    .then(function (r) { return r.json(); })
    .then(function (data) {
      self.gameData = data;
      self.buildInstanceMap();
      self.dom.status.textContent = 'Pronto. Clicca per entrare.';
      self.dom.loading.style.display = 'none';
      self.dom.unlock.style.display = 'block';
      self.dom.instructions.style.display = 'block';
      console.log('CasardiGame: dati gioco caricati', data);
    })
    .catch(function (err) {
      self.dom.status.textContent = 'Errore caricamento game_data.json: ' + err.message;
      console.error(err);
    });
};

// Costruisce una mappa instanceId -> dati per lookup veloce al click
CasardiGame.prototype.buildInstanceMap = function () {
  var self = this;
  this.instanceMap = new Map();
  var inst = this.gameData.instances;
  // Assegna un ID progressivo a ogni istanza per poterla riferire
  inst.forEach(function (it, idx) {
    it._id = idx;
  });
};

// ---------------------------------------------------------------------------
// Pointer lock
// ---------------------------------------------------------------------------
CasardiGame.prototype.lockPointer = function () {
  this.dom.unlock.style.display = 'none';
  this.controls.lock();
};

CasardiGame.prototype.unlockPointer = function () {
  this.controls.unlock();
  this.dom.unlock.style.display = 'block';
};

// ---------------------------------------------------------------------------
// Input
// ---------------------------------------------------------------------------
CasardiGame.prototype.onKeyDown = function (e) {
  this.keys[e.code] = true;
  if (e.code === 'Escape') this.unlockPointer();
  if (e.code === 'KeyE' || e.code === 'KeyF') this.interactSelected();
};

CasardiGame.prototype.onKeyUp = function (e) {
  this.keys[e.code] = false;
};

CasardiGame.prototype.onMouseDown = function (e) {
  if (!this.controls.isLocked) return;
  if (e.button !== 0) return;
  this.raycastSelect();
};

CasardiGame.prototype.onResize = function () {
  this.camera.aspect = window.innerWidth / window.innerHeight;
  this.camera.updateProjectionMatrix();
  this.renderer.setSize(window.innerWidth, window.innerHeight);
};

// ---------------------------------------------------------------------------
// Aggiornamento principale (movimento + collisione)
// ---------------------------------------------------------------------------
CasardiGame.prototype.update = function () {
  var dt = Math.min(this.clock.getDelta(), 0.1);

  if (this.controls.isLocked) {
    this.updateMovement(dt);
    this.camera.position.y = Math.max(this.camera.position.y, 0.1); // non sprofondare
    // Aggiorna altezza occhi se si cammina su rampa
    // (il ground check gestisce già l'altezza assoluta)
  }

  // Aggiorna animazioni attive
  if (this.mixer) this.mixer.update(dt);

  this.renderer.render(this.scene, this.camera);
};

CasardiGame.prototype.updateMovement = function (dt) {
  var dir = new THREE.Vector3();
  this.camera.getWorldDirection(dir);
  dir.y = 0; dir.normalize();

  var right = new THREE.Vector3().crossVectors(this.camera.up, dir).normalize();

  var move = new THREE.Vector3();
  if (this.move.forward !== 0) move.addScaledVector(dir, this.move.forward);
  if (this.move.strafe !== 0)  move.addScaledVector(right, this.move.strafe);
  if (move.length() > 0) move.normalize();

  var speed = (this.move.speed || this.VELOCITY) * dt;
  var newPos = this.camera.position.clone().addScaledVector(move, speed);

  // Collisione: prova il movimento; se c'è un ostacolo, blocca l'asse corrispondente
  if (!this.wouldCollide(newPos, this.RADIUS)) {
    this.camera.position.copy(newPos);
  } else {
    // Prova solo avanti o solo strafa (scivolamento lungo le pareti)
    var onlyForward = this.camera.position.clone().addScaledVector(dir, (this.move.forward !== 0 ? speed : 0));
    if (!this.wouldCollide(onlyForward, this.RADIUS)) this.camera.position.copy(onlyForward);
    var onlyStrafe = this.camera.position.clone().addScaledVector(right, (this.move.strafe !== 0 ? speed : 0));
    if (!this.wouldCollide(onlyStrafe, this.RADIUS)) this.camera.position.copy(onlyStrafe);
  }

  // Gravità / appoggio al suolo (raycast verso il basso)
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

  // Aggiorna input movimento (sprint con Shift)
  this.move.forward = 0; this.move.strafe = 0;
  if (this.keys['KeyW']) this.move.forward = 1;
  if (this.keys['KeyS']) this.move.forward = -1;
  if (this.keys['KeyA']) this.move.strafe = -1;
  if (this.keys['KeyD']) this.move.strafe = 1;
  this.move.speed = this.keys['ShiftLeft'] || this.keys['ShiftRight'] ? this.SPRINT_VELOCITY : this.VELOCITY;
};

// Raycast verso il basso: restituisce il primo oggetto colpito sotto la posizione
CasardiGame.prototype.castDown = function (origin, maxDist) {
  var start = origin.clone();
  start.y += 0.2;
  this.raycaster.set(start, new THREE.Vector3(0, -1, 0));
  this.raycaster.far = maxDist;
  var hits = this.raycaster.intersectObject(this.scene, true);
  if (hits.length > 0) return hits[0];
  return null;
};

// Controllo collisione: posizione + raggio -> true se c'è un ostacolo
CasardiGame.prototype.wouldCollide = function (pos, radius) {
  // Controllo nelle 4 direzioni principali + centro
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
      var dist = hits[h].distance;
      if (dist < radius * 1.05) return true;
    }
  }
  return false;
};

// ---------------------------------------------------------------------------
// Raycast selezione (clic al centro schermo)
// ---------------------------------------------------------------------------
CasardiGame.prototype.raycastSelect = function () {
  var center = new THREE.Vector2(0, 0);
  this.raycaster.setFromCamera(center, this.camera);
  var hits = this.raycaster.intersectObject(this.scene, true);

  // Trova il primo oggetto che non sia cielo/luce; cerca corrispondenza con game_data
  var selected = null;
  for (var i = 0; i < hits.length; i++) {
    var obj = hits[i].object;
    if (!obj || !obj.parent) continue;
    // Cerca se questo oggetto è vicino a un'instance di game_data
    var match = this.findInstanceNear(obj.position);
    if (match) {
      selected = { object: obj, hit: hits[i], instance: match };
      break;
    }
  }

  if (selected) {
    this.selectInstance(selected.instance, selected.object, selected.hit);
  } else {
    this.closePanel();
  }
};

// Trova l'instance di game_data più vicina a una posizione Three.js
CasardiGame.prototype.findInstanceNear = function (pos, maxDist) {
  if (!this.gameData) return null;
  maxDist = maxDist || 2.5;
  var best = null; var bestDist = maxDist;
  var inst = this.gameData.instances;
  for (var i = 0; i < inst.length; i++) {
    var it = inst[i];
    // Converte coordinate Blender -> Three: (x, z, -y)
    var wx = it.x, wy = it.y, wz = it.z;
    var tx = wx, ty = wz, tz = -wy;
    var d = Math.sqrt((tx - pos.x) * (tx - pos.x) + (tz - pos.z) * (tz - pos.z));
    if (d < bestDist) {
      bestDist = d;
      best = it;
    }
  }
  return best;
};

CasardiGame.prototype.selectInstance = function (instance, object, hit) {
  this.selectedInstance = instance;
  var kind = instance.kind || 'static';
  this.dom.panel.style.display = 'block';
  this.dom.panelTitle.textContent = kind.toUpperCase() + ' #' + instance._id;
  this.dom.pKind.textContent = kind;
  var posTxt = instance.x.toFixed(2) + ', ' + instance.y.toFixed(2) + ', ' + instance.z.toFixed(2);
  this.dom.pPos.textContent = posTxt;
  this.dom.pState.textContent = instance.state0 ? ('state0=' + instance.state0.toFixed(2) + ' rad') : 'chiuso';
  var meta = instance.meta || {};
  var metaStr = Object.keys(meta).map(function (k) { return k + '=' + meta[k]; }).join(', ');
  this.dom.pMeta.textContent = metaStr || '—';
  this.dom.btnToggle.textContent = this.isOpen(instance) ? 'Chiudi' : 'Apri';
  this.dom.btnToggle.style.display = (kind === 'door' || kind === 'dleaf' || kind === 'sash') ? 'inline-block' : 'none';
};

CasardiGame.prototype.closePanel = function () {
  this.selectedInstance = null;
  this.dom.panel.style.display = 'none';
};

CasardiGame.prototype.isOpen = function (instance) {
  return (instance.state0 || 0) > 0.05;
};

CasardiGame.prototype.toggleSelected = function () {
  if (!this.selectedInstance) return;
  var inst = this.selectedInstance;
  var kind = inst.kind;
  if (kind !== 'door' && kind !== 'dleaf' && kind !== 'sash') return;

  var targetRot = this.isOpen(inst) ? 0.0 : 1.2; // rad
  this.animateInstance(inst, targetRot);
  this.dom.btnToggle.textContent = this.isOpen(inst) ? 'Chiudi' : 'Apri';
};

CasardiGame.prototype.interactSelected = function () {
  this.toggleSelected();
};

// ---------------------------------------------------------------------------
// Animazione di un oggetto dinamico (porte/finestre)
// ---------------------------------------------------------------------------
CasardiGame.prototype.animateInstance = function (instance, targetRot) {
  var self = this;
  if (!this.mixer) {
    this.mixer = new THREE.AnimationMixer(this.scene);
  }

  // Trova un oggetto nella scena vicino a questa instance (per animazione visuale)
  var obj = this.findMeshNear(instance);
  if (!obj) {
    // Non c'è mesh separata: mostra solo stato nel pannello
    this.selectInstance(instance, null, null);
    return;
  }

  // Crea una clip di rotazione attorno all'asse Y
  var duration = 0.6;
  var frames = 30;
  var times = []; var values = [];
  var startRot = obj.rotation.y;
  for (var f = 0; f <= frames; f++) {
    var t = duration * f / frames;
    var k = f / frames;
    // ease-in-out
    var ease = k < 0.5 ? 2 * k * k : -1 + (4 - 2 * k) * k;
    var rot = startRot + (targetRot - startRot) * ease;
    times.push(t);
    values.push(rot);
  }

  var trackName = '.quaternion' + obj.uuid; // semplice
  // Usa Euler->quaternion: animiamo rotation.y direttamente con proprietà custom
  // Three non supporta interpolazione diretta di .rotation.y senza property binding su .rotation
  // Creiamo un property track su .rotation (Euler) — Three gestisce Euler tracks
  var track = new THREE.NumberKeyframeTrack(obj.uuid + '.rotation.y', times, values);
  var clip = new THREE.AnimationClip('door_' + instance._id, duration, [track]);

  var action = this.mixer.clipAction(clip);
  if (this.activeActions[instance._id]) {
    this.activeActions[instance._id].stop();
  }
  this.activeActions[instance._id] = action;
  action.reset().play();

  // Aggiorna state0 per riflettere lo stato
  instance.state0 = targetRot;
};

// Trova una mesh nella scena vicina a una instance (per animazione)
CasardiGame.prototype.findMeshNear = function (instance) {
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
// Avvio gioco
// ---------------------------------------------------------------------------
window.game = new CasardiGame();
window.game.init();

// Loop di rendering
function animate() {
  requestAnimationFrame(animate);
  if (window.game) window.game.update();
}
animate();
