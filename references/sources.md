# Sources

Blender's documentation site refused automated fetching, so manual pages were read from the manual's
source repository. Property names and behaviour were also read from and measured in Blender 5.3.1.

| Source | URL | Version or date of the source | Used for | Checked |
|---|---|---|---|---|
| Blender manual source: light objects | https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/render/lights/light_object.rst | main branch | Light settings, Normalize, power units | 2026-12-22 |
| Blender manual source: Cycles object settings | https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/render/cycles/object_settings/object_data.rst | main branch | Ray visibility | 2026-12-22 |
| Blender manual source: light linking | https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/render/lights/light_linking.rst | main branch | Include and exclude, engine support | 2026-12-22 |
| Blender manual source: Environment Texture | https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/render/shader_nodes/textures/environment.rst | main branch | Equirectangular mapping, Z up | 2026-12-22 |
| Blender manual source: EEVEE raytracing | https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/render/eevee/render_settings/raytracing.rst | main branch | Screen tracing settings | 2026-12-22 |
| Blender manual source: planar light probe | https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/render/eevee/light_probes/plane.rst | main branch | Planar probe requirements and limits | 2026-12-22 |
| Blender manual source: EEVEE light settings | https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/render/eevee/light_settings.rst | main branch | Custom Distance and Light Threshold | 2026-12-22 |
| Cycles source: Principled closure | https://projects.blender.org/blender/blender/raw/branch/main/intern/cycles/kernel/svm/closure.h | main branch | Anisotropy to alpha mapping | 2026-12-22 |
| PBRT 4th edition: specular reflection and transmission | https://pbr-book.org/4ed/Reflection_Models/Specular_Reflection_and_Transmission | 4th edition | Exact dielectric and conductor Fresnel | 2026-12-22 |
| Filament design document | https://google.github.io/filament/Filament.md.html | current | Schlick, F0 from IOR, anisotropy mapping | 2026-12-22 |
| Wikipedia: Schlick's approximation | https://en.wikipedia.org/wiki/Schlick%27s_approximation | current | Formula check | 2026-12-22 |
| Wikipedia: Fresnel equations | https://en.wikipedia.org/wiki/Fresnel_equations | current | Brewster angle, two-surface glass | 2026-12-22 |
| glTF KHR_materials_anisotropy | https://raw.githubusercontent.com/KhronosGroup/glTF/main/extensions/2.0/Khronos/KHR_materials_anisotropy/README.md | main branch | Anisotropy definition used by Three.js | 2026-12-22 |
| three.js docs: PMREMGenerator | https://threejs.org/docs/pages/PMREMGenerator.html | r188 era | Methods, sizes, disposal | 2026-12-22 |
| three.js docs: Reflector | https://threejs.org/docs/pages/Reflector.html | r188 era | Options, renderer support | 2026-12-22 |
| three.js docs: Scene | https://threejs.org/docs/pages/Scene.html | r188 era | environment, rotation, intensity | 2026-12-22 |
| three.js docs: MeshPhysicalMaterial | https://threejs.org/docs/pages/MeshPhysicalMaterial.html | r188 era | Property ranges | 2026-12-22 |
| three.js migration guide | https://github.com/mrdoob/three.js/wiki/Migration-Guide | to r188 | HDRLoader, rotation, PMREM and SSR changes | 2026-12-22 |
| Fstoppers: a silver card on a reflective bottle | https://fstoppers.com/education/why-silver-card-fixed-reflection-white-paper-couldnt-905324 | article | Family of angles, crediting Light: Science and Magic | 2026-12-22 |

The `Reflector.js`, `PMREMGenerator.js` and physical-material shader chunks of the installed three 0.188.0
package were also read.
