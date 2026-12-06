# Comparaison scientifique — cas nominal

## Nature de la comparaison

Le fichier DWSIM natif contient des états sauvegardés à pleine précision. Il n'a pas été relancé dans DWSIM dans le cadre de ce projet. Python a été exécuté indépendamment à partir des spécifications opératoires et des constantes du XML. Cette comparaison est donc une validation numérique croisée vis-à-vis du fichier sauvegardé, et non une validation expérimentale ou une certification industrielle.

## 1. Résultats quantitatifs

| Indicateur | DWSIM | Python PR | Écart absolu | Écart relatif |
|---|---:|---:|---:|---:|
| Turbine (kW) | 32,210037 | 32,211743 | 0,001707 | 0,00530 % |
| Pompe (kW) | 0,516754882 | 0,516754921 | 0,000000039 | 0,0000075 % |
| Condenseur (kW) | 1243,832781 | 1243,900760 | 0,067979 | 0,00547 % |
| Évaporateur (kW) | 1275,525957 | 1275,595748 | 0,069791 | 0,00547 % |
| Puissance nette (kW) | 31,693282 | 31,694988 | 0,001707 | 0,00539 % |
| Rendement thermique (%) | 2,484723 | 2,484720 | 0,000002 point | 0,00009 % |

Toutes les puissances principales ont un écart relatif inférieur à 0,006 %. Les débits et les compositions globales sont identiques à l'arrondi numérique près, ce qui est attendu car il s'agit des spécifications conservées par le procédé sans mélange entre les circuits. Ce n'est pas une validation indépendante de la justesse de ces entrées.

| Courant | T DWSIM (°C) | T Python PR (°C) | Fraction vapeur DWSIM | Fraction vapeur Python |
|---|---:|---:|---:|---:|
| 1 | 20,000 | 20,000 | 1 | 1 |
| 2 | 10,000 | 10,000 | 0,984684 | 0,984683 |
| 3 | 10,000 | 10,000 | 0 | 0 |
| 4 | 10,077 | 10,077 | 0 | 0 |
| 1A | 20,000 | 20,000 | 1 | 1 |
| Depth water in | 5,000 | 5,000 | 0,172357 | 0,169215 |
| Depth water out | 7,04328 | 6,80316 | 0,190050 | 0,187595 |
| Surface water in | 25,000 | 25,000 | 0 | 0 |
| Surface water out | 23,43416 | 23,43413 | 0 | 0 |

Les températures de saturation de NH₃ dépendent des pressions spécifiées et de la corrélation de pression de vapeur. La turbine donne une légère condensation (environ 1,53 % du NH₃) ; le condenseur liquéfie le reste. La pompe élève la pression du liquide avec une faible consommation mécanique. La chaleur d'évaporation dépasse de peu la chaleur de condensation, ce qui donne environ 31,7 kW nets.

## 2. Origine des écarts

Le fluide froid est un mélange NH₃/H₂O équimolaire et non de l'eau pure. Le calcul d'équilibre de phase à 1 atm est sensible aux règles de mélange, aux coefficients de fugacité, au choix des racines, aux paramètres de la base de données et aux détails de l'algorithme flash. L'écart de titre molaire à l'entrée froide est 0,003142, soit 0,314 point de pourcentage (environ 1,82 % relatif). La température de sortie froide diffère de 0,24012 °C et le titre de sortie de 0,002455 environ. Ce sont des différences de modèle numérique non supprimées par recalage. Leur origine exacte ne peut être établie sans instrumenter les routines internes de DWSIM 8.6.6.0. Le modèle Python est ciblé sur le domaine du flowsheet.

Les différences plus faibles sur les autres états peuvent provenir des conventions de l'équation d'état, des intégrations calorifiques et des tolérances flash/recycle. La source utilise des valeurs sauvegardées, parfois légèrement non convergées ; le fichier contient une différence de pression de recycle de 0,279 Pa dans l'historique.

## 3. Bilans

Les bilans Python sont fermés : débit total et chaque composant, résidu de masse maximal nul ; résidu d'énergie maximal de l'ordre de 1,2×10⁻⁹ kW. La fermeture arithmétique est nécessaire mais ne démontre pas à elle seule l'exactitude physique.

Dans le DWSIM sauvegardé, le plus grand résidu énergétique lu est 0,024633 kW au condenseur, soit environ 0,00198 % de son duty. La valeur est conservée dans les tableaux de bilan plutôt que corrigée artificiellement. L'écart global est 0,024519 kW. Ces résidus sont compatibles avec une précision finie du calcul sauvegardé ; leur cause exacte n'a pas été vérifiée par une nouvelle exécution.

## 4. Sensibilité à la méthode calorique

Le mode alternatif Lee-Kesler indépendant produit environ 31,9147 kW de turbine et 31,3980 kW nets ; les écarts sur les principaux échanges thermiques avoisinent 0,97 %. Ce résultat illustre que le choix calorique affecte les propriétés, et justifie de documenter la sélection PR pour le cas nominal. Il ne prouve pas que la méthode Lee-Kesler est généralement moins précise : il s'agit uniquement d'un accord avec le fichier DWSIM disponible.

## 5. Avantages et limites

| DWSIM | Python |
|---|---|
| Flowsheet visuel, équipements et recycle génériques | Calculs transparents, scripts reproductibles et testables |
| Base de composants et nombreux modèles thermodynamiques | Contrôle des équations et des hypothèses |
| Flashs complexes et convergence multi-équipements | Automatisation des tableaux, écarts et analyses paramétriques |
| Dépendance aux options et tolérances internes | Modèle spécialisé au procédé ; pas de calcul général de stabilité ou dimensionnement |
| Facilité de modifier les équipements | Pas d'interface graphique et pas de base universelle de propriétés |

## 6. Portée industrielle

Le cas décrit un cycle de Rankine à faible gradient thermique, mais la composition du fluide profond n'est pas celle de l'eau océanique. Un dimensionnement réel devrait vérifier la composition des utilités, la faisabilité et la sécurité du fluide ammoniacal, les échangeurs, les pertes de charge et la puissance des pompes d'amenée d'eau. Une efficacité nette électrique de la centrale ne peut donc pas être déduite de la seule puissance mécanique du cycle. Aucune conversion chimique n'est définie, car aucune réaction n'est présente.

## 7. Lecture des fichiers

Les CSV `comparison_all.csv`, `comparison_streams.csv`, `comparison_equipment.csv`, `comparison_performance.csv` et `comparison_balances.csv` donnent les valeurs Python et DWSIM, écarts signés, absolus et relatifs. L'écart relatif est `100|Python−DWSIM|/|DWSIM|`, indéfini pour référence nulle et calculé sur Kelvin pour les températures. Les valeurs de phase absente sont laissées vides. Les diagrammes T–s et P–h relient les états calculés par segments indicatifs, et ne sont pas des profils détaillés internes ni des enveloppes de saturation. Les résultats alternatifs LK sont séparés du cas principal.
