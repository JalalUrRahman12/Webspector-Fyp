import React, { useRef, useEffect } from 'react'
import * as THREE from 'three'

export default function ParticleNetwork({ className = '' }) {
  const mountRef = useRef(null)

  useEffect(() => {
    const el = mountRef.current
    if (!el) return

    // ─── Scene setup ───
    const w = el.clientWidth, h = el.clientHeight
    const scene    = new THREE.Scene()
    const camera   = new THREE.PerspectiveCamera(60, w / h, 0.1, 1000)
    camera.position.z = 80

    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true })
    renderer.setSize(w, h)
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
    renderer.setClearColor(0x000000, 0)
    el.appendChild(renderer.domElement)

    // ─── Particles ───────────────────────────────────────────────
    const COUNT   = 200
    const SPREAD  = 120
    const positions = []
    const velocities = []

    for (let i = 0; i < COUNT; i++) {
      positions.push(
        (Math.random() - 0.5) * SPREAD,
        (Math.random() - 0.5) * SPREAD,
        (Math.random() - 0.5) * 40,
      )
      velocities.push(
        (Math.random() - 0.5) * 0.04,
        (Math.random() - 0.5) * 0.04,
        0,
      )
    }

    const particleGeo = new THREE.BufferGeometry()
    const posArr = new Float32Array(positions)
    particleGeo.setAttribute('position', new THREE.BufferAttribute(posArr, 3))

    const particleMat = new THREE.PointsMaterial({
      color: 0x6366F1,
      size: 0.8,
      transparent: true,
      opacity: 0.55,
      sizeAttenuation: true,
    })
    const points = new THREE.Points(particleGeo, particleMat)
    scene.add(points)

    // ─── Lines ───────────────────────────────────────────────────
    const lineMat = new THREE.LineBasicMaterial({
      color: 0x6366F1,
      transparent: true,
      opacity: 0.12,
    })

    let lineSegments = null

    function updateLines() {
      const pos = particleGeo.attributes.position.array
      const linePositions = []

      for (let i = 0; i < COUNT; i++) {
        for (let j = i + 1; j < COUNT; j++) {
          const ix = i * 3, jx = j * 3
          const dx = pos[ix] - pos[jx]
          const dy = pos[ix+1] - pos[jx+1]
          const dz = pos[ix+2] - pos[jx+2]
          const dist = Math.sqrt(dx*dx + dy*dy + dz*dz)
          if (dist < 22) {
            linePositions.push(pos[ix], pos[ix+1], pos[ix+2])
            linePositions.push(pos[jx], pos[jx+1], pos[jx+2])
          }
        }
      }

      if (lineSegments) {
        scene.remove(lineSegments)
        lineSegments.geometry.dispose()
      }
      const lg = new THREE.BufferGeometry()
      lg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(linePositions), 3))
      lineSegments = new THREE.LineSegments(lg, lineMat)
      scene.add(lineSegments)
    }

    // ─── Mouse interaction ────────────────────────────────────────
    const mouse = { x: 0, y: 0 }
    const onMove = (e) => {
      mouse.x = (e.clientX / window.innerWidth - 0.5) * 2
      mouse.y = -(e.clientY / window.innerHeight - 0.5) * 2
    }
    window.addEventListener('mousemove', onMove)

    // ─── Resize ──────────────────────────────────────────────────
    const onResize = () => {
      const nw = el.clientWidth, nh = el.clientHeight
      renderer.setSize(nw, nh)
      camera.aspect = nw / nh
      camera.updateProjectionMatrix()
    }
    window.addEventListener('resize', onResize)

    // ─── Animation loop ───────────────────────────────────────────
    let frameId
    let tick = 0

    const animate = () => {
      frameId = requestAnimationFrame(animate)
      tick++

      const pos = particleGeo.attributes.position.array

      for (let i = 0; i < COUNT; i++) {
        const ix = i * 3
        pos[ix]   += velocities[i * 3]   + mouse.x * 0.008
        pos[ix+1] += velocities[i * 3+1] + mouse.y * 0.008

        // Bounce wrap
        if (pos[ix]   >  SPREAD / 2) pos[ix]   = -SPREAD / 2
        if (pos[ix]   < -SPREAD / 2) pos[ix]   =  SPREAD / 2
        if (pos[ix+1] >  SPREAD / 2) pos[ix+1] = -SPREAD / 2
        if (pos[ix+1] < -SPREAD / 2) pos[ix+1] =  SPREAD / 2
      }

      particleGeo.attributes.position.needsUpdate = true

      // Rebuild lines every 4 frames for performance
      if (tick % 4 === 0) updateLines()

      // Subtle camera drift following mouse
      camera.position.x += (mouse.x * 8 - camera.position.x) * 0.03
      camera.position.y += (mouse.y * 5 - camera.position.y) * 0.03
      camera.lookAt(scene.position)

      renderer.render(scene, camera)
    }

    animate()

    return () => {
      cancelAnimationFrame(frameId)
      window.removeEventListener('mousemove', onMove)
      window.removeEventListener('resize', onResize)
      renderer.dispose()
      if (el.contains(renderer.domElement)) el.removeChild(renderer.domElement)
    }
  }, [])

  return (
    <div
      ref={mountRef}
      className={className}
      style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}
    />
  )
}
