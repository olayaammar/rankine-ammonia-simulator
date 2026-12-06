# Provenance des données

- `COMPLETE_FLOWSHEET.dwxmz` : fichier natif fourni par l'utilisateur dans l'archive Rankine_Cycle_utilizing_Ammonia_with_Surface_and_Deep-Water_Heat_Exchange.zip, conservé sans modification.
- `Abstract_2.pdf` : résumé de Bellisima D. Chatumba et Emmanuel Mtatiro, Department Chemical Engineering, Marwadi University, Rajkot, Gujarat ; document FOSSEE fourni avec le projet.
- Le XML interne indique DWSIM **8.6.6.0**, sauvegarde du 7 février 2024.
- Les valeurs DWSIM dans les CSV sont lues à pleine précision du XML, non recopiées du PDF arrondi. Les propriétés spécifiques d'enthalpie et d'entropie sont lues dans la phase globale et non dans TotalEnergyFlow, qui comprend une référence de formation.
- `config/operating_conditions.json` sépare les conditions et les constantes d'entrée des références de sortie.
- Les résultats de sortie DWSIM ne sont pas utilisés pour fixer les enthalpies, les titres, les températures ou les puissances calculées en Python.
