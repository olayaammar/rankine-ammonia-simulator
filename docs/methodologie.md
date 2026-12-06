# Méthodologie de modélisation

## 1. Analyse du fichier natif

Le flowsheet comporte une turbine X-1, un condenseur HX-3, une pompe PUMP-1, un évaporateur HX-2 et un recycle R-1. Les flux de chaleur restent séparés des flux d'ammoniac. Deux composants seulement sont déclarés : NH₃ et H₂O. Aucune réaction chimique n'est déclarée. Le document de résumé et le fichier natif sont fournis dans `data/`.

| Spécification | Valeur source |
|---|---:|
| Débit NH₃ dans la boucle | 1 kg/s |
| Pression haute (PUMP-1 Pout) | 854616,59325 Pa |
| Pression basse (X-1 POut) | 613144,93275 Pa |
| Rendement adiabatique turbine | 75 % |
| Rendement pompe | 75 % |
| HX-3, titre vapeur NH₃ sortie | 0 |
| HX-2, titre vapeur NH₃ sortie | 1 |
| Pertes de pression et de chaleur HX | 0 |
| Fluide profond, T/P/débit | 5 °C / 101325 Pa / 35,3563789201 kg/s |
| Fluide de surface, T/P/débit | 25 °C / 101325 Pa / 180,7714591 kg/s |
| Composition molaire fluide profond | 0,5 NH₃ ; 0,5 H₂O |
| Composition fluide de surface | H₂O pure |
| Paramètre binaire PR NH₃–H₂O | −0,2533 |

Les deux échangeurs sont spécifiés en titre vapeur de sortie (OutletVaporFraction1), et non en puissance thermique, aire ou UA imposés. Les pressions sont absolues.

## 2. Modèle d'équilibre

Les constantes critiques, masses molaires, facteurs acentriques, coefficients de pression de vapeur et Cp idéal proviennent des fiches de composants présentes dans le XML DWSIM. Toutes les propriétés internes utilisent T en K et P en Pa.

Pour un composant pur, la corrélation ChemSep (équation 101) est :

`ln(Psat) = A + B/T + C ln(T) + D T^E`.

La saturation est calculée par résolution de `Psat(T) = P` avec Brent. Cette méthode est cohérente avec les spécifications T/titre du flux pur du cas d'origine ; les pressions et températures de saturation ne sont pas copiées des sorties.

Pour le mélange binaire, l'équation d'état de Peng-Robinson est :

`P = RT/(v-b) − a/(v(v+b)+b(v-b))`.

`a_i = 0,45724 R² Tc_i²/Pc_i × [1 + κ_i(1−√(T/Tc_i))]²`.

`κ_i = 0,37464 + 1,54226 ω_i − 0,26992 ω_i²` ; `b_i = 0,07780 RTc_i/Pc_i`.

Règles de mélange : `a = Σ_i Σ_j x_i x_j √(a_i a_j)(1−kij)` et `b = Σ_i x_i b_i`.

Le facteur de compressibilité est obtenu par les racines réelles physiques de la cubique PR :

`Z³ − (1−B)Z² + (A−3B²−2B)Z − (AB−B²−B³) = 0`,

avec `A=aP/(RT)²`, `B=bP/(RT)`. La petite racine est utilisée pour le liquide et la grande pour la vapeur. Le calcul binaire résout les deux équations `x_i φ_i^L = y_i φ_i^V` en logarithmes et vérifie explicitement le résidu. Le titre molaire est déduit de `z=(1−β)x+βy`. Les compositions de phase ne sont pas recopiées des résultats DWSIM.

Le flash binaire est ciblé sur le mélange NH₃/H₂O à basse pression du cas étudié. Il n'est pas un calcul de stabilité universel pour tous les mélanges, températures et pressions.

## 3. Propriétés caloriques

### Mode principal : Peng-Robinson

Cp idéal molaire (ChemSep 16) : `Cp = [A+exp(B/T+C+D T+E T²)]/1000`, en J/(mol K). Intégration numérique de Cp et Cp/T depuis 298,15 K. Entropie idéale : correction `−R ln(P/101325) − R Σ x_i ln(x_i)`.

Enthalpie résiduelle PR :

`Hres = RT(Z−1) + (T da/dT−a)/(2√2 b) ln[(Z+(1+√2)B)/(Z+(1−√2)B)]`.

Entropie résiduelle PR (à T et P identiques) :

`Sres = R ln(Z−B) + (da/dT)/(2√2 b) ln[(Z+(1+√2)B)/(Z+(1−√2)B)]`.

La dérivée `da/dT` est analytique. Les propriétés molaires sont converties en kJ/kg et kJ/(kg K) par division par la masse molaire et 1000. Les états diphasiques sont calculés par pondération massique des propriétés des phases. Le titre massique vaut `β M_v/M_global`.

**Choix de méthode.** Le fichier sauvegardé contient simultanément `EnthalpyEntropyCpCvCalculationMode=LeeKesler` et `LiquidEnthalpyEntropyCpCvCalculationMode_EOS=EOS` dans un package Peng-Robinson. La reproduction indépendante par fonctions résiduelles PR concorde de très près avec les résultats sauvegardés. On utilise donc PR comme mode principal. Ce constat ne constitue pas une preuve du chemin logiciel interne exact de la version 8.6.6.0. Aucun coefficient n'a été ajusté pour obtenir l'accord.

### Alternative Lee-Kesler

Le modèle auxiliaire résout l'équation de Benedict–Webb–Rubin réduite pour deux fluides de référence (simple et de référence), puis interpole les propriétés résiduelles avec `ω/0,3978`. Les paramètres du mélange sont évalués par une règle pseudo-critique Plöcker (interaction calorique unitaire en l'absence d'un paramètre spécifique distinct). Cette variante conserve les mêmes équilibres PR et spécifications d'équipements, afin d'isoler l'effet du modèle calorique. Ce n'est pas une copie des routines DWSIM historiques.

## 4. Opérations unitaires et fermeture du cycle

- **X-1 :** détente adiabatique. Calcul d'un état isentropique à P basse (`s2s=s1`), puis `h2=h1−ηt(h1−h2s)`. La puissance mécanique est `Wt=m(h1−h2)`.
- **HX-3 :** liquide NH₃ saturé en sortie. `Qc=m(h2−h3)`. La température et la fraction vapeur du fluide profond sont calculées par flash PH avec `h_f,out=h_f,in+Qc/m_f`.
- **PUMP-1 :** compression liquide. Densité NH₃ calculée par la corrélation de liquide ChemSep 105 `ρ=A/B^[1+(1−T/C)^D] × M (g/mol)` (kg/m³). `Δh=(P4−P3)/(ρηp×1000)` en kJ/kg. Flash PH pour la température de sortie. L'effet de pression sur la densité d'entrée est négligé ; l'entrée est saturée.
- **HX-2 :** vapeur NH₃ saturée en sortie. `Qe=m(h1A−h4)`, puis flash PH de l'eau de surface pour `h_e,out=h_e,in−Qe/m_e`.
- **R-1 :** la haute pression et le titre vapeur 1 imposent un état unique à l'entrée de la turbine comme à la sortie de l'évaporateur. Le recycle est donc fermé analytiquement, sans itération de déchirement numérique. Le test vérifie que les états 1 et 1A sont identiques. Le fichier DWSIM indique `Converged=true` ; son recycle général utilise des tolérances propres (T=0,1 K, P=10132,5 Pa, débit=0,01 kg/s et enthalpie=1 kJ/kg).

Les flashs PH/PS résolvent les propriétés cibles avec Brent dans le domaine considéré. Pour un corps pur diphasique, le titre est obtenu par interpolation entre les propriétés de saturation. Les deux échangeurs sont calculés avec leur bilan d'énergie et des écarts de température terminaux positifs. Aucun calcul de dimensionnement détaillé (UA, surface, hydraulique) n'est revendiqué.

## 5. Bilans et performances

À chaque équipement : `résidu_m=Σm_in−Σm_out` ; `résidu_E=Σ(mh)_in−Σ(mh)_out+Q_in−W_out`. Les résidus sont également vérifiés par composant NH₃ et H₂O et sur l'ensemble de l'installation. Les puissances des échangeurs sont positives dans leur sens thermique indiqué ; la pompe consomme et la turbine produit.

`Wnet=Wt−Wp`, `ηth=100 Wnet/Qe`, `BWR=100 Wp/Wt`. Le rendement de Carnot est évalué sur les températures absolues de condensation et d'évaporation et sur les températures des deux sources d'entrée. Les puissances auxiliaires des circuits externes, les pertes mécaniques externes et le générateur électrique ne figurent pas dans la source et ne sont donc pas ajoutés.

## 6. Références

1. Chatumba, B. D. & Mtatiro, E. *Rankine Power Plant Cycle Utilizing Ammonia with Surface and Deep-Water Heat Exchange*, FOSSEE, fichier natif et résumé fournis (2024).
2. Peng, D.-Y. & Robinson, D. B. (1976). *A New Two-Constant Equation of State*. Industrial & Engineering Chemistry Fundamentals 15(1), 59–64. DOI: 10.1021/i160057a011.
3. Lee, B. I. & Kesler, M. G. (1975). *A Generalized Thermodynamic Correlation Based on Three-Parameter Corresponding States*. AIChE Journal 21(3), 510–527. DOI: 10.1002/aic.690210313.
4. DWSIM User Guide, Thermodynamic Properties: https://dwsim.org/help/main/53-thermodynamic-properties.html
5. DWSIM User Guide, Lee-Kesler-Plocker: https://dwsim.org/help/main/174-lee-kesler-plocker.html
6. ChemSep data, equation forms: https://www.chemeo.com/docs/chemsep
