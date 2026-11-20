# Remaining limitations (refined Three.js vs Blender Cycles)

## Visual differences that remain

1. **Solid-glass refraction and caustics.**
   - Cycles treats the single-surface decanter as a solid lens, giving strong distortion, a warm glow through the glass body and caustics on the desk.
   - The refined renderer uses a screen-space approximation: thin-walled glass, plus a refracting liquid volume and solid stopper and lens.
   - It cannot show objects outside the screen or behind other refracting objects. Glass casts no shadows or caustics.
2. **Magnifier lens:** it refracts the scene behind it but looks less glassy than Cycles' magnified, high-contrast view.
3. **Global illumination.**
   - The 3×2×2 two-bounce SH irradiance volume (L1) captures large-scale bounce. Local bounce is missing: contact fill under furniture, the moon-pool bounce onto the desk front, the warm desk-to-character bounce.
   - Overall the image is about 15 % darker than Blender, and moonlit surfaces are about 20 % darker. The desk front and drawers are the furthest off.
   - The probes are static (captured at frame 0); moving objects do not change indirect light.
4. **Emissive surfaces do not light the scene:** the night backdrop contributes a little light in Cycles.
5. **Shadow softness:** PCF gives a uniform penumbra. Cycles' area lights give contact-hardening soft shadows. No PCSS implementation was attempted.
6. **Reflections:** one static reflection probe from the room centre. There is no parallax correction, so the clock glass misses Cycles' broad window reflection and the window head shows a slightly brighter grazing reflection.
7. **Dust and rain:** sub-pixel particles are about 20–30 % dimmer than Cycles. Cycles' 1.5 px pixel filter spreads them; MSAA box coverage keeps them sharper.
8. **Door lettering** is never on screen, in either engine, so it was not assessed.

## Shared-asset defect found (not fixed: the original assets must not be modified)

- **Sealed lamp shade:** `shared/gen_scene.py` builds the lamp shade with `lathe(..., cap=True)` (the default), which closes the shade's bottom opening with a disk 2 cm below the light. So in **both** engines the desk lamp is sealed and does not illuminate the desk; the Blender reference's lit papers come from the moon.
- **Inward normals:** the shade's profile is written top-to-bottom, so its normals point inward.
- **Recommended asset fix for production:** `lathe(..., cap=False)` for the shade, with the profile ordered bottom-to-top. Then re-render both engines. The refined Three.js pipeline handles an open shade correctly: double-sided shadow, 5 mm near plane, w = 0 guard.

## Platform constraints (SwiftShader, 2 CPU cores)

- **Clipping bug:** triangles with a vertex exactly on a shadow camera's plane (clip w = 0) are dropped. Worked around with a 0.7 mm light offset; any other point light sitting exactly on a mesh's symmetry axis can trigger it again.
- **Slow operations:** dynamic indexing into large uniform arrays and per-fragment loops are very slow. Use textures for lookup data.
- **Timing noise:** ±15–30 % between identical runs on this shared machine. Benchmark comparisons must be measured on the same day; the original's published 256.5 s was measured under faster conditions.
- **Version pinning:** the custom shader patches target three.js r170 chunk names (`opaque_fragment`, `lights_fragment_begin`, `lights_fragment_maps`, `aomap_fragment`). Upgrading three.js requires re-checking them.

## Unresolved acceptance items

None of the 16 criteria is unresolved. Criteria 6 (glass "convincing"), 10 (lamp "natural") and 11 (shadows) are met with the documented gaps above. Criterion 10 is met *relative to the Blender reference*, whose lamp is also sealed.
