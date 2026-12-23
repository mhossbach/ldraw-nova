# Validation field guide

Use the symptom to select a check. A successful command, a recognized joint, unobstructed material and a stable simulated pose answer different questions.

| Symptom | First check | Evidence status |
|---|---|---|
| Stud matched across air | [Compare the socket plane with a face section](contacts.md#rounded-plate-over-a-single-stud) | Confirmed false match |
| Pin attached at zero insertion | [Intersect the occupied axial intervals](contacts.md#pin-ending-at-the-bore-entrance) | Confirmed importer false match |
| Axle record with no projecting shaft | [Check the actual solid intervals](contacts.md#axle-records-without-a-shaft) | Confirmed false match |
| One cluster across touching tips | [Inspect both sides of the seam](contacts.md#an-importer-bridges-a-butt-joint) | Confirmed support discrepancy |
| Ball joint matches despite interference | [Check size and post direction](recognition.md#generic-ball-matches-do-not-settle-size-or-approach) | Cause unresolved |
| Thin plate or wall missing from one graph | [Compare the intended edges](recognition.md#recognized-by-one-graph-only) | Recognition disputed |
| Higher match count after a shift | [Count physical features and check material](clearance.md#more-records-can-accompany-a-worse-fit) | Coverage limitation |
| Two identical hinge leaves match | [Check finger occupancy](contacts.md#identical-fingers-in-the-same-space) | Confirmed incompatible pairing |
| Hinge disappears when folded | [Check the physical pivot and recognition angle](recognition.md#recognition-changes-with-hinge-angle) | Recognition limit observed |
| Centered stud missing | [Compare the center and corner seats](recognition.md#center-seat-missing-from-one-graph) | Recognition disputed |
| Deeper seat registers but collides | [Check shoulders and steps](recognition.md#a-deeper-placement-gains-a-match-and-collides) | Profile coverage uncertain |
| Reviewed port absent after setup | [Compare installed geometry with the registry](recognition.md#missing-ports-after-a-library-update) | Revision dependency |
| MPD has transform warnings | [Locate the rejected feature](recognition.md#internal-transform-warnings) | Partial coverage |
| Assembly passes with interference | [Separate body checks from material sampling](clearance.md#matched-joints-can-coexist-with-real-interference-in-the-model) | Coverage limitation |
| Small clash varies with pin rotation | [Compare angles and thresholds](clearance.md#angle-dependent-residuals) | Effect observed, cause suspected |
| Loose or one-ended assembly holds | [Inspect clusters and the intended load path](simulation.md#a-loose-part-can-pass) | Method limitation |
| Small changes disappear below tolerance | [Distinguish threshold and resolution](clearance.md#thresholds-are-not-resolution) | Sampling limit |
| Attached assembly moves | [Check orientation and floor contact](simulation.md#a-connected-assembly-can-move) | Method limitation |
| Same matches but different stability | [Compare support changes](simulation.md#compare-support-changes-at-fixed-local-engagement) | Pose dependent |
| Simulated joint seems too strong | [Read the imported assumptions](simulation.md#limits-inherited-from-the-saved-scenes) | Method limitation |
| Friction masks a swing | [Check orientation and joint assumptions](simulation.md#friction-can-hide-a-missing-restraint) | Method limitation |

**Coordinates.** One stud pitch is 20 LDU. Negative Y is up. Apply the part rotation and translation to local features before comparing them in world coordinates.

**Read results in order.** Inspect Nova errors, warnings, individual contacts and confirmed versus optimistic groups. Check actual joint engagement and all material pairs, including neighbors. Inspect imported connections, support clusters and what touches the floor. Interpret the hold last. Report remaining uncertainty separately for geometry, attachment and stability.

**Scope.** “Confirmed” here describes a contradiction between a recorded match and specific digital geometry. The reports do not isolate a faulty source line or establish real-world behavior. “Suspected” marks an explanation or possible omission. Method limits apply even when software behaves as designed.

[Reproduction and field definitions](reproduction.md) · [Shared trial ledger](../evidence.csv) · [Construction index](../construction/README.md)

[Changes and open questions](../CHANGELOG.md)
