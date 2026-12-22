# From occupied studs to mechanical evidence

**No published parameter below calibrates Nova.** A connector match answers “where could these parts engage?” A capacity is a limit on force or moment. Stiffness describes the slope of a load–deflection curve. A release rule needs a failure mode and a measured transition. The four quantities are not interchangeable.

## What the papers support

### Luo et al. (2015), [Legolization: Optimizing LEGO Designs](https://www.cs.columbia.edu/~yonghao/siga15/luo-Legolization.pdf)

Full paper, §6, Figs. 4–5, Eqs. 6–8, limitations and Appendix A (Fig. 16). The authors model rigid bricks with friction forces at contact points, lateral support forces and normal reactions. They impose force **and** torque balance per brick and maximize the smallest remaining friction capacity. A connected layout can still have no feasible load distribution. They explicitly note that a stable final layout can have unstable intermediate assemblies.

Appendix A compares vertical and torque-driven separation. For the selected torque arrangement they varied brick size, overlap and hanging position over 70 cases, with three trials per case and 10 g increments. They fitted a common limiting friction term using moment balances and the largest retained weight. Their `T = 71.658 g × 9.8 m/s²` converts to **0.702 N per modeled friction contact point**, not per stud, not N/mm, and not the force to press in a brick. The shared capacity across different contact geometries is an assumption.

**Implication:** vary the lever and support orientation, measure several steps, and distinguish demand from capacity. A seam reduction should not be taken as a strength improvement. Nova reports areas, contact positions and distances, not Luo's force reserve. It does not solve for load distribution.

### Waßmann and Weicker (2012), [Maximum Flow Networks for Stability Analysis of LEGO® Structures](https://doi.org/10.1007/978-3-642-33090-2_70)

The [publisher abstract](https://link.springer.com/chapter/10.1007/978-3-642-33090-2_70) describes a two-phase flow approach: distribute compression and tension, then model moments. The authors describe a sufficient criterion within their model. The chapter's full text was not available for this review. For the quantitative assumptions below the source is **Kollsker §2.2.2 and §2.5.2**, not an independent reading of their experiments.

Kollsker reports a nominal **2.5 N per engaged knob** for uniform tension, `T_joint = k × T_knob`, and a fulcrum estimate `M_joint = T_joint × L/2` for the specified overlap and pivot geometry. For one 8 mm pitch, 2.5 N × 4 mm gives 10 N·mm (0.01 N·m). Two studs along the lever direction can increase both force capacity and average distance to the pivot. Two abreast need not double that distance. Do not substitute the part length or the distance to Nova's hull edge for `L/2`.

**Implication:** a path around the plate is evidence of an alternative route, not a guarantee that it can transmit the required wrench. A graph cut can identify a test region, not the forces in its cut edges. Opposing moments can cancel and several paths can share load. Do not fix every cut edge or assume equal sharing by default.

### Torkil Kollsker (2020), [Mathematical Models and Algorithms for Optimisation of the LEGO Construction Problem](https://backend.orbit.dtu.dk/ws/portalfiles/portal/236623063/PhD_Thesis_Torkil_Kollsker.pdf)

Full thesis, especially §§2.2.2, 2.4–2.5 and 6.6. Kollsker interprets the four friction terms in the stud idealization as approximately `4 × 0.702 = 2.81 N` **per knob**. This is an interpretation of Luo's value, not four separately measured pull-off tests. It is of similar order to the 2.5 N convention, not evidence for an exact universal constant. In §6.6 the alternative discretization distributes the whole joint capacity over **four extreme points of the joint**, each assigned `k × 2.5 N / 4`. These are different counting conventions.

The thesis explores stiffness-based links and discusses why linear stiffness cannot capture changing gap, contact, slip and compression states. The experimental link coefficients in that numerical formulation are not a measured stud force–displacement law. The discussion around Eq. 2.26 and Fig. 2.17 shows how ignoring dependence on normal force can give a misleading failure prediction. A normal reaction can modify available friction; the direction and manner of loading matter.

**Implication:** compare model and measurement for rotation as well as translation and record individual edge openings. A feasible static solution does not predict deflection; small displacement in one simulated fixture does not establish equilibrium capacity under another load.

### Lee et al. (2018), [Soft LEGO: Bottom-Up Design Platform for Soft Robotics](https://doi.org/10.1109/IROS.2018.8593546)

Scope: [indexed abstract](https://api.openalex.org/works/https://doi.org/10.1109/iros.2018.8593546) and [author laboratory listing](https://www.biorobotics.snu.ac.kr/refereec-conference-papers); the full paper was not available for this review. The paper describes **purpose-designed soft modules**, including pneumatic, bending and channel bricks. It combines finite-element design exploration with experiments on flexures and demonstrates assemblies. This is not interchangeable with the behavior of a conventional rigid molded plate. No numerical connector parameter is attributed to this paper here.

**Implication:** separate compliance of a component from compliance of its interface. Track marks on the base, both sides of the connector and mid-span. Do not infer the joint law from tip displacement alone or transfer a soft-material result to a rigid stud.

## Calibration decisions for Nova

| Observable | Quantity | What it can constrain |
|---|---|---|
| Relative motion under several small reversible loads | `ΔF/Δx` (N/mm), `ΔM/Δθ` (N·mm/rad) | Effective translational and rotational stiffness for that configuration; compare loading/unloading slopes. |
| Last seated and first detached mass at a measured perpendicular arm | Force interval (N), moment interval (N·mm) | Capacity under that mode and fixture, not stiffness. An intact specimen at the cap gives only a lower bound. |
| Two edge gaps, lateral slip, onset of loss of a seat | mm and failure sequence | Whether a normal-opening rule is even a useful approximation. |
| Several arm lengths, reversed directions and a second backing | Relative response across trials | Whether an apparent joint law instead reflects plate flexure, support compliance or preload. |

Nova uses **four numerical point constraints per matched seat**, not four physical friction elements. They resist motion in all directions. Their 1.6 mm radius and 2 ms solver time constant are modeling choices. The 0.5 mm illustrative opening limit disables a seat; there is no measured friction coefficient, shear release, snap-in curve or validated pull-off force. Dividing a literature force by this assumed gap would invent a stiffness. Neither milliseconds nor a friction capacity can be copied into an elastic spring law.

Follow the [physical protocol](cantilever-calibration.md): measure relative motions below release first, then test release intervals separately. Replay the actual force history, backing and preload, check timestep and mass sensitivity, and hold out specimens, layouts and lever arms. Reject a parameter set that matches a single displacement but predicts the wrong failure mode. Keep Nomadic as a validation example rather than fitting to its projection count.
