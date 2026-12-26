import { Suspense, useEffect, useMemo, useRef } from 'react';
import { Canvas } from '@react-three/fiber';
import { CameraControls, Loader, useTexture } from '@react-three/drei';
import { media } from '../api/client.js';

const HALL_W = 12;
const ROW_GAP = 5;
const HEIGHT = 5.5;
const EYE = 1.8;

/** Exhibits alternate between the left and right wall, one pair per row going deeper into the hall. */
export function layoutExhibits(n) {
  return Array.from({ length: n }, (_, i) => {
    const left = i % 2 === 0;
    return { x: left ? -HALL_W / 2 + 0.07 : HALL_W / 2 - 0.07, z: -4 - Math.floor(i / 2) * ROW_GAP, normal: left ? 1 : -1, rotY: left ? Math.PI / 2 : -Math.PI / 2 };
  });
}

function Frame({ exhibit, pose, active, onSelect }) {
  const tex = useTexture(media(exhibit.image_url));
  const aspect = tex.image.width / tex.image.height;
  const w = Math.min(3.8, 2.3 * aspect);
  const h = w / aspect;
  return (
    <group position={[pose.x, 2, pose.z]} rotation={[0, pose.rotY, 0]}
           onClick={(e) => { e.stopPropagation(); onSelect(); }}
           onPointerOver={() => { document.body.style.cursor = 'pointer'; }}
           onPointerOut={() => { document.body.style.cursor = ''; }}>
<<<<<<< HEAD
      <mesh position={[0, 0, -0.03]}><boxGeometry args={[w + 0.34, h + 0.34, 0.08]} /><meshStandardMaterial color={active ? '#d49b35' : '#362318'} /></mesh>
=======
      <mesh position={[0, 0, -0.03]}><boxGeometry args={[w + 0.34, h + 0.34, 0.08]} /><meshStandardMaterial color={active ? '#B18A4D' : '#49352B'} /></mesh>
>>>>>>> origin/main
      <mesh position={[0, 0, 0.02]}><planeGeometry args={[w, h]} /><meshBasicMaterial map={tex} toneMapped={false} /></mesh>
    </group>
  );
}

function Hall({ rows }) {
  const front = 6;
  const back = -4 - (rows - 1) * ROW_GAP - 4;
  const len = front - back;
  const cz = (front + back) / 2;
<<<<<<< HEAD
  const wall = '#e6dac6';
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, cz]}><planeGeometry args={[HALL_W, len]} /><meshStandardMaterial color="#3b271a" /></mesh>
      <mesh rotation={[Math.PI / 2, 0, 0]} position={[0, HEIGHT, cz]}><planeGeometry args={[HALL_W, len]} /><meshStandardMaterial color="#f5eee2" /></mesh>
      <mesh rotation={[0, Math.PI / 2, 0]} position={[-HALL_W / 2, HEIGHT / 2, cz]}><planeGeometry args={[len, HEIGHT]} /><meshStandardMaterial color={wall} /></mesh>
      <mesh rotation={[0, -Math.PI / 2, 0]} position={[HALL_W / 2, HEIGHT / 2, cz]}><planeGeometry args={[len, HEIGHT]} /><meshStandardMaterial color={wall} /></mesh>
      <mesh position={[0, HEIGHT / 2, back]}><planeGeometry args={[HALL_W, HEIGHT]} /><meshStandardMaterial color={wall} /></mesh>
      {/* gold skirting line along both walls */}
      {[-1, 1].map((s) => (
        <mesh key={s} position={[s * (HALL_W / 2 - 0.02), 0.12, cz]}><boxGeometry args={[0.04, 0.24, len]} /><meshStandardMaterial color="#d49b35" /></mesh>
=======
  const wall = '#D8C3A5';
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, cz]}><planeGeometry args={[HALL_W, len]} /><meshStandardMaterial color="#49352B" /></mesh>
      <mesh rotation={[Math.PI / 2, 0, 0]} position={[0, HEIGHT, cz]}><planeGeometry args={[HALL_W, len]} /><meshStandardMaterial color="#F3EBDD" /></mesh>
      <mesh rotation={[0, Math.PI / 2, 0]} position={[-HALL_W / 2, HEIGHT / 2, cz]}><planeGeometry args={[len, HEIGHT]} /><meshStandardMaterial color={wall} /></mesh>
      <mesh rotation={[0, -Math.PI / 2, 0]} position={[HALL_W / 2, HEIGHT / 2, cz]}><planeGeometry args={[len, HEIGHT]} /><meshStandardMaterial color={wall} /></mesh>
      <mesh position={[0, HEIGHT / 2, back]}><planeGeometry args={[HALL_W, HEIGHT]} /><meshStandardMaterial color={wall} /></mesh>
      {/* antique gold skirting line along both walls */}
      {[-1, 1].map((s) => (
        <mesh key={s} position={[s * (HALL_W / 2 - 0.02), 0.12, cz]}><boxGeometry args={[0.04, 0.24, len]} /><meshStandardMaterial color="#B18A4D" /></mesh>
>>>>>>> origin/main
      ))}
    </group>
  );
}

function Rig({ poses, index }) {
  const ref = useRef();
  useEffect(() => {
    const c = ref.current;
    if (!c) return;
    if (index == null || !poses[index]) c.setLookAt(0, EYE, 7, 0, EYE, -2, true);
    else {
      const p = poses[index];
      c.setLookAt(p.x + p.normal * 4.4, EYE + 0.1, p.z, p.x, EYE + 0.2, p.z, true);
    }
  }, [index, poses]);
  return <CameraControls ref={ref} makeDefault smoothTime={0.4} minDistance={1} maxDistance={10} dollySpeed={0.6} />;
}

export default function TourScene({ exhibits, index, onSelect }) {
  const poses = useMemo(() => layoutExhibits(exhibits.length), [exhibits.length]);
  const rows = Math.max(1, Math.ceil(exhibits.length / 2));
  return (
    <>
      <Canvas camera={{ position: [0, EYE, 7], fov: 62 }} dpr={[1, 2]} aria-label="3D gallery">
<<<<<<< HEAD
        <color attach="background" args={['#241710']} />
=======
        <color attach="background" args={['#33241C']} />
>>>>>>> origin/main
        <ambientLight intensity={1.1} />
        <directionalLight position={[3, 5, 4]} intensity={0.7} />
        <Hall rows={rows} />
        <Suspense fallback={null}>
          {exhibits.map((ex, i) => (
            <Frame key={`${ex.image_url}-${i}`} exhibit={ex} pose={poses[i]} active={index === i} onSelect={() => onSelect(i)} />
          ))}
        </Suspense>
        <Rig poses={poses} index={index} />
      </Canvas>
<<<<<<< HEAD
      <Loader containerStyles={{ background: '#241710' }} barStyles={{ background: '#d49b35' }} dataStyles={{ color: '#f7f1e6', fontFamily: 'inherit' }} />
=======
      <Loader containerStyles={{ background: '#33241C' }} barStyles={{ background: '#B18A4D' }} dataStyles={{ color: '#F3EBDD', fontFamily: 'inherit' }} />
>>>>>>> origin/main
    </>
  );
}
