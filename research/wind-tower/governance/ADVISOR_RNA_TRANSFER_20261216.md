# RNA native motion and transfer validation 2026-12-16

- Native moving-source pilot: run 49704154789, artifact 16956027973. 101 synchronized frames, 3 × 40 nodes. Force and moment closure 9.7398845e-6 and 1.1440413e-5.
- Native R57 topology: run 49704393235, artifact 16956583015; 3 × 51 beam nodes, 150 B31 elements, 308 total RNA nodes.
- Fixed vs virtual moving transfer: run 49704928455, artifact 16957056470. Fixed mapping has large artificial offset moments; held for local dynamics. Virtual moving configuration is interpolated from actual OpenFAST geometry; no actual FE rotation or solution.
- Archive run 49705006152 succeeded; receipts and CSVs stored here. Large original artifacts retain expiration.
- Actual code references: OpenFAST v3.5.3 ModMesh.f90 lines 276–390, ModMesh_Mapping.f90 lines 5032–5163, AeroDyn_IO.f90 lines 283–320. Source implementation retained in experiment scripts.
- Full 700 s replay 49704558300 still in progress at publication. No Abaqus execution.
