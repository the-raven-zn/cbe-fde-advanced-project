> **Fictional case.** Crescent Basin Energy (CBE), its people, systems, numbers and data are invented for this course.

# Systems
See `data/systems_inventory.csv`.
- **SAP S/4HANA** holds maintenance, materials and finance. A staging table can receive records; the API is only partly documented. The first request to the legacy maintenance module after idle time can take 11 seconds, so integrations need timeouts.
- **DocVault** holds scans of invoices and permits (keyword search only). **PlantHist** holds sensor data. **12 site shared drives** hold photos named IMG_xxxx.
- **Najm Cloud** (in-country). Extension takes about two weeks.
- **No gateway and no evaluation tooling exist.** Studio Agents is the low-code agent builder (10 agents).
