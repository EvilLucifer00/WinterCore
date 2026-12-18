"use client";

import { useEffect, useRef, useState } from "react";
import * as THREE from "three";

/**
 * Generates a high-contrast warm-cream / frost-blue studio environment map
 * inspired by backlit macro ice-crystal photography.
 */
function createIceEnvMap(renderer) {
  const scene = new THREE.Scene();

  const canvas = document.createElement("canvas");
  canvas.width = 512;
  canvas.height = 256;
  const ctx = canvas.getContext("2d");

  const grad = ctx.createLinearGradient(0, 0, canvas.width, canvas.height);
  grad.addColorStop(0.0, "#fff2cf");
  grad.addColorStop(0.24, "#d8e6f8");
  grad.addColorStop(0.46, "#0d1a38");
  grad.addColorStop(0.66, "#1d3866");
  grad.addColorStop(0.84, "#88bef8");
  grad.addColorStop(1.0, "#f0f7ff");
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  const strips = [
    { x: 24, y: 18, w: 110, h: 18, c: "rgba(255,248,225,1)" },
    { x: 40, y: 80, w: 120, h: 36, c: "rgba(255,238,195,0.95)" },
    { x: 188, y: 12, w: 132, h: 18, c: "rgba(255,255,255,1)" },
    { x: 356, y: 34, w: 112, h: 28, c: "rgba(182,224,255,1)" },
    { x: 332, y: 110, w: 140, h: 48, c: "rgba(128,188,255,0.92)" },
    { x: 150, y: 188, w: 210, h: 22, c: "rgba(220,238,255,0.85)" },
    { x: 10, y: 170, w: 90, h: 34, c: "rgba(245,222,175,0.88)" },
  ];
  for (const s of strips) {
    ctx.fillStyle = s.c;
    ctx.fillRect(s.x, s.y, s.w, s.h);
  }

  const texture = new THREE.CanvasTexture(canvas);
  texture.mapping = THREE.EquirectangularReflectionMapping;
  texture.colorSpace = THREE.SRGBColorSpace;
  scene.background = texture;

  const pmrem = new THREE.PMREMGenerator(renderer);
  const envRT = pmrem.fromScene(scene, 0.02);
  texture.dispose();
  pmrem.dispose();

  return envRT;
}

/**
 * Soft circular radial texture for Three.js particle sprites (eliminates square pixel boxes).
 */
function createRoundParticleTexture() {
  const size = 64;
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext("2d");

  const r = size / 2;
  const grad = ctx.createRadialGradient(r, r, 0, r, r, r);
  grad.addColorStop(0.0, "rgba(255,255,255,1)");
  grad.addColorStop(0.28, "rgba(220,238,255,0.85)");
  grad.addColorStop(0.65, "rgba(160,202,248,0.22)");
  grad.addColorStop(1.0, "rgba(160,202,248,0)");
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, size, size);

  return new THREE.CanvasTexture(canvas);
}

/**
 * Extrudes a 2D shape with sleek knife-edge bevels, centered strictly along Z.
 */
function createCrystalMesh(
  shape,
  depth,
  bevelSize,
  bevelThickness,
  material,
  edgeMaterial,
  disposables,
  edgeThreshold = 14,
  depthPrePassMaterial = null
) {
  const geo = new THREE.ExtrudeGeometry(shape, {
    depth,
    bevelEnabled: true,
    bevelSegments: 1,
    steps: 1,
    bevelSize,
    bevelThickness,
    curveSegments: 1,
  });
  geo.translate(0, 0, -depth / 2);
  disposables.geometries.push(geo);

  const group = new THREE.Group();
  // Two-pass single-surface fill: depth pre-pass records the closest crystal face,
  // then stencil-guarded frosted ice shades each pixel exactly once (no dark overlap boxes).
  if (material) {
    if (depthPrePassMaterial) {
      const depthMesh = new THREE.Mesh(geo, depthPrePassMaterial);
      depthMesh.renderOrder = 0;
      group.add(depthMesh);
    }
    const mesh = new THREE.Mesh(geo, material);
    mesh.renderOrder = 1;
    group.add(mesh);
  }

  if (edgeMaterial) {
    const edgesGeo = new THREE.EdgesGeometry(geo, edgeThreshold);
    disposables.geometries.push(edgesGeo);
    const lines = new THREE.LineSegments(edgesGeo, edgeMaterial);
    lines.renderOrder = 2;
    group.add(lines);
  }

  return group;
}

function makeHexShape(outerR, innerR = 0, rotOffset = -Math.PI / 6) {
  const shape = new THREE.Shape();
  for (let i = 0; i < 6; i++) {
    const a = (i * Math.PI) / 3 + rotOffset;
    const x = Math.cos(a) * outerR;
    const y = Math.sin(a) * outerR;
    if (i === 0) shape.moveTo(x, y);
    else shape.lineTo(x, y);
  }
  shape.closePath();

  if (innerR > 0) {
    const hole = new THREE.Path();
    for (let i = 0; i < 6; i++) {
      const a = (i * Math.PI) / 3 + rotOffset;
      const x = Math.cos(a) * innerR;
      const y = Math.sin(a) * innerR;
      if (i === 0) hole.moveTo(x, y);
      else hole.lineTo(x, y);
    }
    hole.closePath();
    shape.holes.push(hole);
  }
  return shape;
}

/**
 * Finely serrated primary crystal arm running radially along +Y (r=0.10 to tip r=2.34).
 * Intricate stepped notches and barbs eliminate any chunky/boxy silhouette.
 */
function makePrimaryPlateShape() {
  const pts = [
    [-0.045, 0.1],
    [-0.095, 0.24],
    [-0.068, 0.36],
    [-0.14, 0.46],
    [-0.092, 0.56],
    [-0.22, 0.68],
    [-0.17, 0.78],
    [-0.31, 0.9],
    [-0.23, 1.0],
    [-0.14, 1.06],
    [-0.08, 1.15],
    [-0.2, 1.27],
    [-0.12, 1.35],
    [-0.34, 1.46],
    [-0.48, 1.56],
    [-0.41, 1.66],
    [-0.53, 1.74],
    [-0.36, 1.82],
    [-0.22, 1.8],
    [-0.3, 1.92],
    [-0.19, 2.02],
    [-0.12, 2.08],
    [-0.18, 2.18],
    [-0.08, 2.26],
    [0.0, 2.34],
  ];
  const s = new THREE.Shape();
  s.moveTo(pts[0][0], pts[0][1]);
  for (let i = 1; i < pts.length; i++) s.lineTo(pts[i][0], pts[i][1]);
  for (let i = pts.length - 2; i >= 0; i--) s.lineTo(-pts[i][0], pts[i][1]);
  s.closePath();
  return s;
}

/**
 * Feathery, deeply notched dendritic side branch extending along +X from 0 to length.
 */
function makeDendriticBranchShape(length = 1.0, width = 0.14) {
  const pts = [
    [0.0, -width * 0.24],
    [length * 0.14, -width * 0.36],
    [length * 0.24, -width * 0.92],
    [length * 0.31, -width * 0.44],
    [length * 0.44, -width * 1.18],
    [length * 0.54, -width * 0.5],
    [length * 0.67, -width * 1.26],
    [length * 0.77, -width * 0.62],
    [length * 0.87, -width * 0.92],
    [length * 0.92, -width * 0.32],
    [length, 0.0],
  ];
  const s = new THREE.Shape();
  s.moveTo(pts[0][0], pts[0][1]);
  for (let i = 1; i < pts.length; i++) s.lineTo(pts[i][0], pts[i][1]);
  for (let i = pts.length - 2; i >= 0; i--) s.lineTo(pts[i][0], -pts[i][1]);
  s.closePath();
  return s;
}

/**
 * Fine serrated crystal rib running radially from yStart to yEnd.
 */
function makeRibShape(yStart, yEnd, halfW) {
  const s = new THREE.Shape();
  const len = yEnd - yStart;
  s.moveTo(-halfW * 0.55, yStart);
  s.lineTo(-halfW, yStart + len * 0.14);
  s.lineTo(-halfW * 0.82, yStart + len * 0.52);
  s.lineTo(-halfW * 1.05, yStart + len * 0.72);
  s.lineTo(-halfW * 0.6, yEnd - 0.07);
  s.lineTo(0, yEnd);
  s.lineTo(halfW * 0.6, yEnd - 0.07);
  s.lineTo(halfW * 1.05, yStart + len * 0.72);
  s.lineTo(halfW * 0.82, yStart + len * 0.52);
  s.lineTo(halfW, yStart + len * 0.14);
  s.lineTo(halfW * 0.55, yStart);
  s.closePath();
  return s;
}

/**
 * Sharp needle-barbed tertiary spur along +X.
 */
function makeSpurShape(length = 0.34, halfW = 0.032) {
  const s = new THREE.Shape();
  s.moveTo(0, -halfW * 0.4);
  s.lineTo(length * 0.36, -halfW * 0.9);
  s.lineTo(length * 0.58, -halfW * 0.48);
  s.lineTo(length * 0.78, -halfW * 0.85);
  s.lineTo(length, 0);
  s.lineTo(length * 0.78, halfW * 0.85);
  s.lineTo(length * 0.58, halfW * 0.48);
  s.lineTo(length * 0.36, halfW * 0.9);
  s.lineTo(0, halfW * 0.4);
  s.closePath();
  return s;
}

/**
 * Writes smooth radial + directional + bevel-aware vertex colors across every
 * fill mesh so flat extruded blades gain rich sapphire-to-cyan-to-frost depth
 * and subtle warm-left / cool-right lighting echoing backlit macro ice photos.
 */
function applyIceDepthGradients(root, glassPlateMat, crystalFacetMat, spineMat) {
  root.updateMatrixWorld(true);
  const v = new THREE.Vector3();
  const n = new THREE.Vector3();
  const cInner = new THREE.Color();
  const cMid = new THREE.Color();
  const cOuter = new THREE.Color();
  const cWarmBias = new THREE.Color("#f3e0b8");
  const cCoolBias = new THREE.Color("#2a7be0");
  const cTmp = new THREE.Color();

  const ramps = new Map([
    [
      glassPlateMat,
      { inner: "#0a2559", mid: "#13458f", outer: "#2d7dd6", biasAmt: 0.12 },
    ],
    [
      crystalFacetMat,
      { inner: "#113d7a", mid: "#2472cc", outer: "#7cc8ff", biasAmt: 0.14 },
    ],
    [
      spineMat,
      { inner: "#9e732e", mid: "#d9b468", outer: "#f8e6bb", biasAmt: 0.06 },
    ],
  ]);

  root.traverse((obj) => {
    if (!obj.isMesh) return;
    const ramp = ramps.get(obj.material);
    if (!ramp) return;

    const geo = obj.geometry;
    const pos = geo.attributes.position;
    const norm = geo.attributes.normal;
    if (!pos) return;

    cInner.set(ramp.inner);
    cMid.set(ramp.mid);
    cOuter.set(ramp.outer);

    const colors = new Float32Array(pos.count * 3);
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i).applyMatrix4(obj.matrixWorld);
      const r = Math.hypot(v.x, v.y);
      const t = THREE.MathUtils.clamp((r - 0.12) / 2.25, 0, 1);

      if (t < 0.52) {
        cTmp.copy(cInner).lerp(cMid, t / 0.52);
      } else {
        cTmp.copy(cMid).lerp(cOuter, (t - 0.52) / 0.48);
      }

      // Subtle warm bottom-left to cool top-right chromatic depth shift
      const diag = THREE.MathUtils.clamp((-v.x * 0.65 - v.y * 0.45) / 2.4, -1, 1);
      if (diag > 0) {
        cTmp.lerp(cWarmBias, diag * ramp.biasAmt);
      } else {
        cTmp.lerp(cCoolBias, -diag * ramp.biasAmt * 0.75);
      }

      // Crisp bevel edge brightening vs deeper flat interior facets
      if (norm) {
        n.fromBufferAttribute(norm, i);
        const isBevel = Math.abs(n.z) < 0.85;
        const shade = isBevel ? 1.2 : 0.86 + t * 0.18;
        cTmp.multiplyScalar(shade);
      }

      // Slight organic front/back Z separation so thickness catches light as you spin
      if (v.z < -0.004) {
        cTmp.multiplyScalar(0.88);
      }

      colors[i * 3] = Math.min(cTmp.r, 1);
      colors[i * 3 + 1] = Math.min(cTmp.g, 1);
      colors[i * 3 + 2] = Math.min(cTmp.b, 1);
    }

    geo.setAttribute("color", new THREE.BufferAttribute(colors, 3));
  });
}

function buildSnowflakeGroup() {
  const disposables = { geometries: [], materials: [], textures: [] };
  const root = new THREE.Group();

  const particleTex = createRoundParticleTexture();
  disposables.textures.push(particleTex);

  // Opaque depth-only pre-pass keeps only the front-most crystal surface per pixel
  // so translucent frosted ice fills cleanly without dark overlapping box seams.
  const depthPrePassMat = new THREE.MeshBasicMaterial({
    colorWrite: false,
    depthWrite: true,
    side: THREE.FrontSide,
    polygonOffset: true,
    polygonOffsetFactor: 0.5,
    polygonOffsetUnits: 1,
  });

  const iceFillBase = {
    transparent: true,
    depthWrite: false,
    depthFunc: THREE.LessEqualDepth,
    stencilWrite: true,
    stencilRef: 1,
    stencilFunc: THREE.NotEqualStencilFunc,
    stencilZPass: THREE.ReplaceStencilOp,
    side: THREE.FrontSide,
  };

  // Rich frosted glacier depth driven by per-vertex radial + bevel gradients
  // (base color white so vertex colors don't double-darken).
  const glassPlateMat = new THREE.MeshPhysicalMaterial({
    ...iceFillBase,
    color: new THREE.Color("#ffffff"),
    vertexColors: true,
    emissive: new THREE.Color("#0b2859"),
    emissiveIntensity: 0.24,
    roughness: 0.24,
    metalness: 0.14,
    clearcoat: 0.42,
    clearcoatRoughness: 0.22,
    iridescence: 0.42,
    iridescenceIOR: 1.36,
    iridescenceThicknessRange: [180, 420],
    envMapIntensity: 1.0,
    opacity: 0.58,
  });

  const crystalFacetMat = new THREE.MeshPhysicalMaterial({
    ...iceFillBase,
    color: new THREE.Color("#ffffff"),
    vertexColors: true,
    emissive: new THREE.Color("#103466"),
    emissiveIntensity: 0.22,
    roughness: 0.18,
    metalness: 0.18,
    clearcoat: 0.52,
    clearcoatRoughness: 0.18,
    iridescence: 0.52,
    iridescenceIOR: 1.38,
    iridescenceThicknessRange: [160, 420],
    envMapIntensity: 1.2,
    opacity: 0.64,
  });

  const spineMat = new THREE.MeshPhysicalMaterial({
    ...iceFillBase,
    color: new THREE.Color("#ffffff"),
    vertexColors: true,
    emissive: new THREE.Color("#4a3412"),
    emissiveIntensity: 0.2,
    roughness: 0.16,
    metalness: 0.34,
    clearcoat: 0.46,
    clearcoatRoughness: 0.18,
    envMapIntensity: 1.3,
    opacity: 0.78,
  });

  // Multi-depth color-graded edge lines: deep glacier blue (back) -> bright ice (mid) -> warm gold (front ridges)
  // depthTest: false preserves every outline exactly as in the unoccluded render.
  const edgeCoolMat = new THREE.LineBasicMaterial({
    color: new THREE.Color("#7dc4ff"),
    transparent: true,
    opacity: 0.88,
    depthTest: false,
  });

  const edgeWarmMat = new THREE.LineBasicMaterial({
    color: new THREE.Color("#f4e0b2"),
    transparent: true,
    opacity: 0.96,
    depthTest: false,
  });

  const edgeFaintMat = new THREE.LineBasicMaterial({
    color: new THREE.Color("#3b82e6"),
    transparent: true,
    opacity: 0.72,
    depthTest: false,
  });

  disposables.materials.push(
    depthPrePassMat,
    glassPlateMat,
    crystalFacetMat,
    spineMat,
    edgeCoolMat,
    edgeWarmMat,
    edgeFaintMat
  );

  const addCrystal = (...args) => createCrystalMesh(...args, depthPrePassMat);

  // Clean layered central hexagonal core (no overlapping ghost collar boxes)
  root.add(
    addCrystal(
      makeHexShape(0.38, 0.06),
      0.068,
      0.012,
      0.016,
      crystalFacetMat,
      edgeCoolMat,
      disposables,
      28
    )
  );
  root.add(
    addCrystal(
      makeHexShape(0.22, 0.11),
      0.108,
      0.008,
      0.014,
      spineMat,
      edgeWarmMat,
      disposables,
      28
    )
  );

  const primaryPlateShape = makePrimaryPlateShape();
  const centerSpineShape = makeRibShape(0.08, 2.3, 0.024);
  const railShape = makeRibShape(0.18, 2.08, 0.013);
  const midBranchShape = makeDendriticBranchShape(0.98, 0.15);
  const midBranchSpineShape = makeSpurShape(0.88, 0.02);
  const tertiarySpurShape = makeSpurShape(0.36, 0.03);
  const quaternaryNeedleShape = makeSpurShape(0.2, 0.02);
  const innerWingShape = makeDendriticBranchShape(0.54, 0.12);
  const outerChevronShape = makeDendriticBranchShape(0.52, 0.12);
  const tipSpurShape = makeSpurShape(0.3, 0.026);
  const crownBarbShape = makeSpurShape(0.2, 0.02);

  for (let i = 0; i < 6; i++) {
    const armGroup = new THREE.Group();
    armGroup.rotation.z = (i * Math.PI) / 3;

    // 1. Finely serrated primary crystal blade
    armGroup.add(
      addCrystal(
        primaryPlateShape,
        0.044,
        0.01,
        0.014,
        crystalFacetMat,
        edgeCoolMat,
        disposables,
        28
      )
    );

    // 2. Central hollow-channel triple parallel crystal ribs proud of the blade
    const centerSpine = addCrystal(
      centerSpineShape,
      0.088,
      0.008,
      0.014,
      spineMat,
      edgeWarmMat,
      disposables,
      28
    );
    armGroup.add(centerSpine);

    for (const side of [-1, 1]) {
      const rail = addCrystal(
        railShape,
        0.068,
        0.005,
        0.009,
        crystalFacetMat,
        edgeCoolMat,
        disposables,
        30
      );
      rail.position.set(side * 0.052, 0, 0);
      armGroup.add(rail);

      // Tier 1: Inner faceted shoulder branch
      const innerWing = addCrystal(
        innerWingShape,
        0.036,
        0.007,
        0.01,
        glassPlateMat,
        edgeFaintMat,
        disposables,
        28
      );
      innerWing.position.set(0, 0.36, -0.006);
      innerWing.rotation.z = side === 1 ? Math.PI / 3 : Math.PI - Math.PI / 3;
      armGroup.add(innerWing);

      // Tier 2: Sweeping serrated primary dendritic branch
      const midBranch = addCrystal(
        midBranchShape,
        0.042,
        0.008,
        0.012,
        crystalFacetMat,
        edgeCoolMat,
        disposables,
        28
      );
      midBranch.position.set(0, 0.72, -0.002);
      midBranch.rotation.z = side === 1 ? Math.PI / 6 : Math.PI - Math.PI / 6;
      armGroup.add(midBranch);

      const branchSpine = addCrystal(
        midBranchSpineShape,
        0.072,
        0.006,
        0.01,
        spineMat,
        edgeWarmMat,
        disposables,
        28
      );
      branchSpine.position.set(0, 0.72, 0);
      branchSpine.rotation.z = side === 1 ? Math.PI / 6 : Math.PI - Math.PI / 6;
      armGroup.add(branchSpine);

      // Tertiary & quaternary feathery needle branchlets along each mid branch
      const branchPivot = new THREE.Group();
      branchPivot.position.set(0, 0.72, 0);
      branchPivot.rotation.z = side === 1 ? Math.PI / 6 : Math.PI - Math.PI / 6;
      for (const bSide of [-1, 1]) {
        const spurA = addCrystal(
          tertiarySpurShape,
          0.036,
          0.005,
          0.008,
          crystalFacetMat,
          edgeCoolMat,
          disposables,
          28
        );
        spurA.position.set(0.32, 0, 0);
        spurA.rotation.z = bSide * (Math.PI / 3);
        branchPivot.add(spurA);

        const spurB = addCrystal(
          tipSpurShape,
          0.032,
          0.004,
          0.006,
          glassPlateMat,
          edgeCoolMat,
          disposables,
          28
        );
        spurB.position.set(0.56, 0, 0);
        spurB.rotation.z = bSide * (Math.PI / 3);
        branchPivot.add(spurB);

        const needleC = addCrystal(
          quaternaryNeedleShape,
          0.028,
          0.004,
          0.006,
          spineMat,
          edgeWarmMat,
          disposables,
          28
        );
        needleC.position.set(0.76, 0, 0);
        needleC.rotation.z = bSide * (Math.PI / 3);
        branchPivot.add(needleC);
      }
      armGroup.add(branchPivot);

      // Tier 3: Outer serrated chevron branch
      const outerChevron = addCrystal(
        outerChevronShape,
        0.04,
        0.007,
        0.01,
        crystalFacetMat,
        edgeCoolMat,
        disposables,
        28
      );
      outerChevron.position.set(0, 1.38, 0);
      outerChevron.rotation.z = side === 1 ? Math.PI / 5.2 : Math.PI - Math.PI / 5.2;
      armGroup.add(outerChevron);

      // Tier 4: Twin outer micro-spurs framing the tip
      const tipSpur = addCrystal(
        tipSpurShape,
        0.036,
        0.004,
        0.008,
        spineMat,
        edgeWarmMat,
        disposables,
        28
      );
      tipSpur.position.set(side * 0.025, 1.84, 0);
      tipSpur.rotation.z = side === 1 ? Math.PI / 5 : Math.PI - Math.PI / 5;
      armGroup.add(tipSpur);

      // Tier 5: Fine crown barbs at the very needle apex
      const crownBarb = addCrystal(
        crownBarbShape,
        0.03,
        0.003,
        0.006,
        crystalFacetMat,
        edgeWarmMat,
        disposables,
        28
      );
      crownBarb.position.set(side * 0.02, 2.08, 0);
      crownBarb.rotation.z = side === 1 ? Math.PI / 4.2 : Math.PI - Math.PI / 4.2;
      armGroup.add(crownBarb);
    }

    // Subtle organic faceted ice platelets echoing the macro photo's depth
    if (i === 1 || i === 4) {
      const platelet = addCrystal(
        makeHexShape(0.12, 0.035),
        0.048,
        0.007,
        0.01,
        spineMat,
        edgeWarmMat,
        disposables,
        28
      );
      platelet.position.set(i === 1 ? 0.62 : -0.45, 1.24, 0.008);
      armGroup.add(platelet);
    }
    if (i === 0 || i === 3) {
      const bead = addCrystal(
        makeHexShape(0.075, 0.022),
        0.052,
        0.007,
        0.01,
        crystalFacetMat,
        edgeCoolMat,
        disposables,
        28
      );
      bead.position.set(i === 0 ? -0.26 : 0.24, 1.58, 0.008);
      armGroup.add(bead);
    }

    root.add(armGroup);
  }

  // Soft circular floating frost motes (using radial alpha sprite -> ZERO square box edges!)
  const moteCount = 38;
  const motePositions = new Float32Array(moteCount * 3);
  for (let i = 0; i < moteCount; i++) {
    const r = 1.1 + ((i * 73) % 100) / 80; // stays comfortably inside view sphere
    const theta = i * 2.39996;
    const z = (((i * 41) % 100) / 50 - 1) * 0.9;
    motePositions[i * 3] = Math.cos(theta) * r;
    motePositions[i * 3 + 1] = Math.sin(theta) * r;
    motePositions[i * 3 + 2] = z;
  }
  const moteGeo = new THREE.BufferGeometry();
  moteGeo.setAttribute("position", new THREE.BufferAttribute(motePositions, 3));
  const moteMat = new THREE.PointsMaterial({
    map: particleTex,
    color: new THREE.Color("#dcebff"),
    size: 0.11,
    transparent: true,
    opacity: 0.55,
    depthTest: false,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  disposables.geometries.push(moteGeo);
  disposables.materials.push(moteMat);
  const motes = new THREE.Points(moteGeo, moteMat);
  motes.renderOrder = 3;
  root.add(motes);

  applyIceDepthGradients(root, glassPlateMat, crystalFacetMat, spineMat);
  root.rotation.set(-0.2, 0.3, 0.06);
  return { root, disposables };
}

export function SnowflakeCanvas() {
  const containerRef = useRef(null);
  const stateRef = useRef({
    autoRotate: true,
    isDragging: false,
    lastX: 0,
    lastY: 0,
    velX: 0,
    velY: 0.0032,
    velZ: 0.0008,
    targetReset: false,
  });

  const [webglFailed, setWebglFailed] = useState(false);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const prefersReduced =
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    if (prefersReduced) {
      stateRef.current.autoRotate = false;
      stateRef.current.velY = 0;
      stateRef.current.velZ = 0;
    }

    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({
        antialias: true,
        alpha: true,
        stencil: true,
        powerPreference: "high-performance",
      });
    } catch {
      queueMicrotask(() => setWebglFailed(true));
      return;
    }

    const width = container.clientWidth || 500;
    const height = container.clientHeight || 500;
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.28;
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    // Subtle atmospheric fog matching --bg-main gives strong near-vs-far 3D depth as you rotate
    scene.fog = new THREE.Fog("#0d172e", 7.1, 11.4);
    const envRT = createIceEnvMap(renderer);
    scene.environment = envRT.texture;

    const camera = new THREE.PerspectiveCamera(34, width / height, 0.1, 40);
    // Generous distance so rotating tips & soft motes never clip against canvas bounds
    camera.position.set(0, 0, 8.6);

    scene.add(new THREE.HemisphereLight(0xb8d8ff, 0x091226, 0.52));

    const warmKey = new THREE.DirectionalLight(0xf7dfb0, 3.2);
    warmKey.position.set(-5.8, -2.6, 5.0);
    scene.add(warmKey);

    const coolRim = new THREE.DirectionalLight(0x6db6ff, 3.4);
    coolRim.position.set(5.8, 3.8, 3.4);
    scene.add(coolRim);

    const topGlint = new THREE.DirectionalLight(0xeef6ff, 1.25);
    topGlint.position.set(0.5, 5.5, 4.2);
    scene.add(topGlint);

    const backLight = new THREE.DirectionalLight(0x528ae0, 2.2);
    backLight.position.set(0, 0.8, -6.5);
    scene.add(backLight);

    const { root: snowflake, disposables } = buildSnowflakeGroup();
    scene.add(snowflake);

    const dom = renderer.domElement;
    dom.style.touchAction = "none";
    dom.style.cursor = "grab";
    dom.style.outline = "none";
    dom.style.display = "block";

    const onPointerDown = (e) => {
      stateRef.current.isDragging = true;
      stateRef.current.targetReset = false;
      stateRef.current.lastX = e.clientX;
      stateRef.current.lastY = e.clientY;
      dom.style.cursor = "grabbing";
      try {
        dom.setPointerCapture(e.pointerId);
      } catch {
        // ignore if unsupported
      }
    };

    const onPointerMove = (e) => {
      if (!stateRef.current.isDragging) return;
      const dx = e.clientX - stateRef.current.lastX;
      const dy = e.clientY - stateRef.current.lastY;
      stateRef.current.lastX = e.clientX;
      stateRef.current.lastY = e.clientY;

      const rotSpeed = 0.0085;
      snowflake.rotation.y += dx * rotSpeed;
      snowflake.rotation.x += dy * rotSpeed;

      stateRef.current.velY = dx * rotSpeed;
      stateRef.current.velX = dy * rotSpeed;
      stateRef.current.velZ = dx * 0.0012;
    };

    const onPointerUp = (e) => {
      if (!stateRef.current.isDragging) return;
      stateRef.current.isDragging = false;
      dom.style.cursor = "grab";
      try {
        dom.releasePointerCapture(e.pointerId);
      } catch {
        // ignore
      }
    };

    const onDoubleClick = () => {
      stateRef.current.targetReset = true;
      stateRef.current.velX = 0;
      stateRef.current.velY = 0;
      stateRef.current.velZ = 0;
    };

    dom.addEventListener("pointerdown", onPointerDown);
    dom.addEventListener("pointermove", onPointerMove);
    dom.addEventListener("pointerup", onPointerUp);
    dom.addEventListener("pointercancel", onPointerUp);
    dom.addEventListener("dblclick", onDoubleClick);

    const resizeObserver = new ResizeObserver((entries) => {
      const rect = entries[0]?.contentRect;
      if (!rect || rect.width === 0 || rect.height === 0) return;
      camera.aspect = rect.width / rect.height;
      camera.updateProjectionMatrix();
      renderer.setSize(rect.width, rect.height);
    });
    resizeObserver.observe(container);

    let rafId = 0;
    const animate = () => {
      rafId = requestAnimationFrame(animate);
      const st = stateRef.current;

      if (!st.isDragging) {
        if (st.targetReset) {
          snowflake.rotation.x += (-0.2 - snowflake.rotation.x) * 0.08;
          snowflake.rotation.y += (0.3 - snowflake.rotation.y) * 0.08;
          snowflake.rotation.z += (0.06 - snowflake.rotation.z) * 0.08;
          if (
            Math.abs(snowflake.rotation.x + 0.2) < 0.005 &&
            Math.abs(snowflake.rotation.y - 0.3) < 0.005
          ) {
            st.targetReset = false;
          }
        } else {
          snowflake.rotation.y += st.velY;
          snowflake.rotation.x += st.velX;
          snowflake.rotation.z += st.velZ;

          const damping = 0.96;
          st.velX *= damping;
          if (st.autoRotate) {
            st.velY = st.velY * 0.97 + 0.0032 * 0.03;
            st.velZ = st.velZ * 0.96 + 0.0009 * 0.04;
          } else {
            st.velY *= damping;
            st.velZ *= damping;
          }
        }
      }

      renderer.render(scene, camera);
    };
    animate();

    return () => {
      cancelAnimationFrame(rafId);
      resizeObserver.disconnect();
      dom.removeEventListener("pointerdown", onPointerDown);
      dom.removeEventListener("pointermove", onPointerMove);
      dom.removeEventListener("pointerup", onPointerUp);
      dom.removeEventListener("pointercancel", onPointerUp);
      dom.removeEventListener("dblclick", onDoubleClick);
      disposables.geometries.forEach((g) => g.dispose());
      disposables.materials.forEach((m) => m.dispose());
      disposables.textures.forEach((t) => t.dispose());
      envRT.dispose();
      renderer.dispose();
      if (dom.parentNode === container) container.removeChild(dom);
    };
  }, []);

  const onKeyDown = (e) => {
    const step = 0.035;
    if (e.key === "ArrowLeft") {
      e.preventDefault();
      stateRef.current.velY -= step;
    } else if (e.key === "ArrowRight") {
      e.preventDefault();
      stateRef.current.velY += step;
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      stateRef.current.velX -= step;
    } else if (e.key === "ArrowDown") {
      e.preventDefault();
      stateRef.current.velX += step;
    } else if (e.key === " ") {
      e.preventDefault();
      const next = !stateRef.current.autoRotate;
      stateRef.current.autoRotate = next;
      stateRef.current.velX = 0;
      stateRef.current.velY = next ? 0.0036 : 0;
      stateRef.current.velZ = next ? 0.0009 : 0;
    }
  };

  if (webglFailed) {
    return null;
  }

  return (
    <div className="flex items-center justify-center">
      <div
        ref={containerRef}
        tabIndex={0}
        onKeyDown={onKeyDown}
        role="img"
        aria-label="Interactive 3D crystalline snowflake. Drag or use arrow keys to rotate, flick to spin, press Space to pause or resume, and double-click to reset."
        className="h-[400px] w-full sm:h-[460px] lg:h-[520px] outline-none"
      />
    </div>
  );
}
