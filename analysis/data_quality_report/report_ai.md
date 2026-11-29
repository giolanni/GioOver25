# GioOver2.5 - Data Quality Report

Report diagnostico READ-ONLY. Le anomalie euristiche non implicano automaticamente dati errati.

## Riepilogo

- Modalità: **quick**
- Classifiche analizzate: **342** (5250 squadre/righe)
- Risultati storici: non analizzati in quick mode
- Laboratory: non analizzato in quick mode
- CRITICAL: **0**
- WARNING: **43**
- INFO: **60**

## Priorità per analisi IA

Analizzare prima i CRITICAL. Prima di bonificare verificare sempre il formato reale della competizione e lo storico sorgente. WARNING/INFO possono essere legittimi (rinvii, campionati dispari, formati speciali).

## CRITICAL (0)

Nessuna anomalia.

## WARNING (43)

### WARNING-001 · ST_GROUP_AGGREGATED · Algeria_Ligue2
- Area: `standings`
- Dettaglio: Classifica unica con 32 squadre; formato GROUPS con 2 gruppi (dimensioni: 16|16).
- Verifica suggerita: Verificare che ranking gap, posizione e PPG usino il girone corretto. Il numero totale di squadre puo' essere legittimo.
- Sorgente: `data\storico\classifiche_calcolate\Algeria_Ligue2.csv`

### WARNING-002 · ST_GROUP_AGGREGATED · Argentina_PrimeraNacional
- Area: `standings`
- Dettaglio: Classifica unica con 36 squadre; formato ZONES con 2 gruppi (dimensioni: 18|18).
- Verifica suggerita: Verificare che ranking gap, posizione e PPG usino il girone corretto. Il numero totale di squadre puo' essere legittimo.
- Sorgente: `data\storico\classifiche_calcolate\Argentina_PrimeraNacional.csv`

### WARNING-003 · ST_PLAYED_SPREAD · Austria_Regionalliga_West
- Area: `standings`
- Dettaglio: Played min=13, max=17, delta=4; min: Altach U21; max: Hohenems, SC Imst, Schwaz, Kitzbuhel, Dornbirn, Fugen, Rothis, Kufstein, Lauterach, Lochau, FC Lustenau.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Austria_Regionalliga_West.csv`

### WARNING-004 · ST_PLAYED_SPREAD · Austria_Salzburg
- Area: `standings`
- Dettaglio: Played min=11, max=16, delta=5; min: Seekirchen U21; max: Strasswalchen, Thalgau.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Austria_Salzburg.csv`

### WARNING-005 · ST_PLAYED_SPREAD · Bulgaria_ThirdLeagueNorthWest
- Area: `standings`
- Dettaglio: Played min=4, max=12, delta=8; min: Juventus Malchika; max: Mezdra, Yantra Polski Trambesh, Etar 2, Partizan Cerven Brjag.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Bulgaria_ThirdLeagueNorthWest.csv`

### WARNING-006 · ST_GROUP_AGGREGATED · CongoDr_Ligue1
- Area: `standings`
- Dettaglio: Classifica unica con 26 squadre; formato GROUPS con 2 gruppi (dimensioni: 13|13).
- Verifica suggerita: Verificare che ranking gap, posizione e PPG usino il girone corretto. Il numero totale di squadre puo' essere legittimo.
- Sorgente: `data\storico\classifiche_calcolate\CongoDr_Ligue1.csv`

### WARNING-007 · ST_PLAYED_SPREAD · CongoDr_Ligue1
- Area: `standings`
- Dettaglio: Played min=2, max=7, delta=5; min: Mazembe; max: Malole, Dauphins Noirs, Tanganyika, AS New Soger.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\CongoDr_Ligue1.csv`

### WARNING-008 · ST_PLAYED_SPREAD · England_IsthmianLeaguePremierDivision
- Area: `standings`
- Dettaglio: Played min=13, max=19, delta=6; min: Cray Wanderers; max: Welling, Lewes, Chatham, Maldon & Tiptree, Three Bridges.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\England_IsthmianLeaguePremierDivision.csv`

### WARNING-009 · ST_PLAYED_SPREAD · England_ProfessionalDevelopmentLeague
- Area: `standings`
- Dettaglio: Played min=6, max=10, delta=4; min: Huddersfield U21, Millwall U21; max: Charlton U21, QPR U21.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\England_ProfessionalDevelopmentLeague.csv`

### WARNING-010 · ST_PLAYED_SPREAD · England_SouthernLeaguePremierCentral
- Area: `standings`
- Dettaglio: Played min=16, max=20, delta=4; min: Alvechurch, Worcester, Redditch; max: Bury Town, Rushall, Stratford, Leamington.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\England_SouthernLeaguePremierCentral.csv`

### WARNING-011 · ST_PLAYED_SPREAD · England_SouthernLeaguePremierSouth
- Area: `standings`
- Dettaglio: Played min=15, max=19, delta=4; min: Wimborne, Berkhamsted; max: Poole, Gosport, Havant & W, Evesham, Chippenham, Bracknell.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\England_SouthernLeaguePremierSouth.csv`

### WARNING-012 · ST_PLAYED_SPREAD · Estonia_Esiliiga
- Area: `standings`
- Dettaglio: Played min=1, max=36, delta=35; min: Tulevik; max: FC Tallinn.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Estonia_Esiliiga.csv`

### WARNING-013 · ST_PLAYED_SPREAD · Estonia_Meistriliiga
- Area: `standings`
- Dettaglio: Played min=1, max=37, delta=36; min: Viimsi JK; max: Kuressaare.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Estonia_Meistriliiga.csv`

### WARNING-014 · ST_PLAYED_SPREAD · Finland_Veikkausliiga
- Area: `standings`
- Dettaglio: Played min=2, max=29, delta=27; min: PK-35; max: Inter Turku, HJK, KuPS, Oulu, Gnistan, VPS.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Finland_Veikkausliiga.csv`

### WARNING-015 · ST_GROUP_AGGREGATED · Ghana_DivisionOneLeague
- Area: `standings`
- Dettaglio: Classifica unica con 48 squadre; formato GROUPS con 4 gruppi (dimensioni: 16|16|8|8).
- Verifica suggerita: Verificare che ranking gap, posizione e PPG usino il girone corretto. Il numero totale di squadre puo' essere legittimo.
- Sorgente: `data\storico\classifiche_calcolate\Ghana_DivisionOneLeague.csv`

### WARNING-016 · ST_PLAYED_SPREAD · HongKong_PremierLeague
- Area: `standings`
- Dettaglio: Played min=6, max=10, delta=4; min: Hong Kong FC; max: Hong Kong Rangers.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\HongKong_PremierLeague.csv`

### WARNING-017 · ST_PLAYED_SPREAD · Israele_LigaAlefNorth
- Area: `standings`
- Dettaglio: Played min=4, max=10, delta=6; min: Tzeirey Um El Fahem; max: Ironi Nesher, MS Tira, Hapoel Karmiel, Nahariya, Maccabi Neve Shaanan Eldad, M. Kiryat Ata-Bialik, Maccabi Nujeidat Ahmad, Hapoel Ihud Bnei Jatt, Hapoel Bnei Musmus, Hapoel Tirat Karmel, Araba.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Israele_LigaAlefNorth.csv`

### WARNING-018 · ST_PLAYED_SPREAD · Kenya_PremierLeague
- Area: `standings`
- Dettaglio: Played min=5, max=9, delta=4; min: Tusker; max: Leopards, APS Bomet, Bandari, Mathare Utd., Ulinzi Stars, Posta Rangers.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Kenya_PremierLeague.csv`

### WARNING-019 · ST_PLAYED_SPREAD · Latvia_Virsliga
- Area: `standings`
- Dettaglio: Played min=2, max=38, delta=36; min: Valmiera; max: Tukums 2000.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Latvia_Virsliga.csv`

### WARNING-020 · ST_PLAYED_SPREAD · Libano_PremierLeague
- Area: `standings`
- Dettaglio: Played min=2, max=7, delta=5; min: Al Ghazieh; max: Jwayya, Safa, Al Ahed, Tadamon, Tripoli, Al Hikma, Al Sahel, Al Akhaa Al Ahli.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Libano_PremierLeague.csv`

### WARNING-021 · ST_GROUP_AGGREGATED · Libia_PremierLeague
- Area: `standings`
- Dettaglio: Classifica unica con 28 squadre; formato GROUPS con 2 gruppi (dimensioni: 14|14).
- Verifica suggerita: Verificare che ranking gap, posizione e PPG usino il girone corretto. Il numero totale di squadre puo' essere legittimo.
- Sorgente: `data\storico\classifiche_calcolate\Libia_PremierLeague.csv`

### WARNING-022 · ST_PLAYED_SPREAD · Lithuania_ILyga
- Area: `standings`
- Dettaglio: Played min=1, max=31, delta=30; min: Sveikata; max: Babrungas, FK Minija, Hegelmann Litauen 2.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Lithuania_ILyga.csv`

### WARNING-023 · ST_PLAYED_SPREAD · Lithuania_Toplyga
- Area: `standings`
- Dettaglio: Played min=2, max=34, delta=32; min: FK Minija; max: FA Siauliai.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Lithuania_Toplyga.csv`

### WARNING-024 · ST_PLAYED_SPREAD · Mexico_LigaExpansionMX_Apertura
- Area: `standings`
- Dettaglio: Played min=14, max=20, delta=6; min: Cruz Azul Hidalgo; max: Atl. Morelia, Atletico La Paz.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Mexico_LigaExpansionMX_Apertura.csv`

### WARNING-025 · ST_PLAYED_SPREAD · Mozambico_Mocambola
- Area: `standings`
- Dettaglio: Played min=16, max=20, delta=4; min: Costa do Sol, Chingale de Tete; max: Ferroviario Nacala.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Mozambico_Mocambola.csv`

### WARNING-026 · ST_TOO_MANY_TEAMS_UNREGISTERED · Nigeria_NNL
- Area: `standings`
- Dettaglio: Classifica con 33 squadre; formato non censito (vecchio limite generico 22).
- Verifica suggerita: Censire il formato in docs/maps/league_group_registry.csv e verificare la classifica.
- Sorgente: `data\storico\classifiche_calcolate\Nigeria_NNL.csv`

### WARNING-027 · ST_PLAYED_SPREAD · Norway_OBOSLigaen
- Area: `standings`
- Dettaglio: Played min=2, max=31, delta=29; min: Kjelsås; max: Odd, Bryne, Sogndal.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Norway_OBOSLigaen.csv`

### WARNING-028 · ST_PLAYED_SPREAD · Ruanda_PremierLeague
- Area: `standings`
- Dettaglio: Played min=5, max=9, delta=4; min: APR; max: Marines, Gorilla, Musanze, Sunrise, Amagaju, Police, Etoile de L'Est, Gasogi United.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Ruanda_PremierLeague.csv`

### WARNING-029 · ST_GROUP_AGGREGATED · SaudiArabia_Division2
- Area: `standings`
- Dettaglio: Classifica unica con 32 squadre; formato GROUPS con 2 gruppi (dimensioni: 16|16).
- Verifica suggerita: Verificare che ranking gap, posizione e PPG usino il girone corretto. Il numero totale di squadre puo' essere legittimo.
- Sorgente: `data\storico\classifiche_calcolate\SaudiArabia_Division2.csv`

### WARNING-030 · ST_PLAYED_SPREAD · SaudiArabia_Division2
- Area: `standings`
- Dettaglio: Played min=3, max=8, delta=5; min: Hottain; max: Al Sharq, Al Sahel, Wej SC, Al Qwarah, Al Entesar, Al Arabi, Al Najoom, Al Taraji, Al Jubail, Jubbah, Afief, Al Qous.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\SaudiArabia_Division2.csv`

### WARNING-031 · ST_PLAYED_SPREAD · Sweden_Allsvenskan
- Area: `standings`
- Dettaglio: Played min=1, max=29, delta=28; min: Varberg, Östersund; max: Hammarby, Sirius, Djurgarden, Hacken, Elfsborg, Västerås SK, GAIS, Malmo FF, AIK Stockholm, Göteborg, Brommapojkarna, Mjallby, Kalmar, Orgryte, Halmstad, Degerfors.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Sweden_Allsvenskan.csv`

### WARNING-032 · ST_PLAYED_SPREAD · Sweden_Division2_SodraGotaland
- Area: `standings`
- Dettaglio: Played min=2, max=28, delta=26; min: Croatia Malmo; max: Torns.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Sweden_Division2_SodraGotaland.csv`

### WARNING-033 · ST_PLAYED_SPREAD · Sweden_Superettan
- Area: `standings`
- Dettaglio: Played min=1, max=31, delta=30; min: Lunds, Enkoping SK; max: Örebro, Norrby.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Sweden_Superettan.csv`

### WARNING-034 · ST_GROUP_AGGREGATED · Tunisia_Ligue2
- Area: `standings`
- Dettaglio: Classifica unica con 28 squadre; formato GROUPS con 2 gruppi (dimensioni: 14|14).
- Verifica suggerita: Verificare che ranking gap, posizione e PPG usino il girone corretto. Il numero totale di squadre puo' essere legittimo.
- Sorgente: `data\storico\classifiche_calcolate\Tunisia_Ligue2.csv`

### WARNING-035 · ST_GROUP_AGGREGATED · USA_MLS
- Area: `standings`
- Dettaglio: Classifica unica con 30 squadre; formato CONFERENCES con 2 gruppi (dimensioni: non dichiarate).
- Verifica suggerita: Verificare che ranking gap, posizione e PPG usino il girone corretto. Il numero totale di squadre puo' essere legittimo.
- Sorgente: `data\storico\classifiche_calcolate\USA_MLS.csv`

### WARNING-036 · ST_GROUP_AGGREGATED · USA_USLChampionship
- Area: `standings`
- Dettaglio: Classifica unica con 25 squadre; formato CONFERENCES con 2 gruppi (dimensioni: 13|12).
- Verifica suggerita: Verificare che ranking gap, posizione e PPG usino il girone corretto. Il numero totale di squadre puo' essere legittimo.
- Sorgente: `data\storico\classifiche_calcolate\USA_USLChampionship.csv`

### WARNING-037 · ST_PLAYED_SPREAD · USA_USLChampionship
- Area: `standings`
- Dettaglio: Played min=30, max=34, delta=4; min: Orange County SC, Oakland Roots, Las Vegas Lights, Indy Eleven, Loudoun, Birmingham Legion, Monterey Bay, Brooklyn, Sporting Jax; max: Sacramento Republic, Louisville City.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\USA_USLChampionship.csv`

### WARNING-038 · ST_PLAYED_SPREAD · USA_USLLeagueOne
- Area: `standings`
- Dettaglio: Played min=32, max=36, delta=4; min: Westchester SC, Sarasota Paradise, Corpus Christi FC, AV Alta, Greenville, New York Cosmos; max: Boise.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\USA_USLLeagueOne.csv`

### WARNING-039 · ST_PLAYED_SPREAD · Uganda_PremierLeague
- Area: `standings`
- Dettaglio: Played min=7, max=12, delta=5; min: Kitara; max: Villa, Vipers, Police, Lugazi.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Uganda_PremierLeague.csv`

### WARNING-040 · ST_PLAYED_SPREAD · Ukraine_PershaLiga
- Area: `standings`
- Dettaglio: Played min=13, max=17, delta=4; min: FC Chernihiv; max: Fenix Mariupol, Viktoria, Oleksandriya, SC Poltava, Nyva Ternopil, Prykarpattya, UCSA, Zhytomyr 2, Probiy Horodenka.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Ukraine_PershaLiga.csv`

### WARNING-041 · ST_PLAYED_SPREAD · Venezuela_LigaFUTVE2
- Area: `standings`
- Dettaglio: Played min=12, max=18, delta=6; min: Mineros, Dynamo Puerto, Avila, Frontera, Maritimo; max: Barquisimeto.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Venezuela_LigaFUTVE2.csv`

### WARNING-042 · ST_PLAYED_SPREAD · Vietnam_VLeague2
- Area: `standings`
- Dettaglio: Played min=1, max=8, delta=7; min: Becamex HCMC; max: Hung Yen, Thai Nguyen, Ho Chi Minh City, Aurora Saigon United, PVF-CAND, Khanh Hoa, Van Hien, Quy Nhon United, Thep Can Tho, Xuan Thien Phu Tho, Hue, Long An, Lam Dong.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Vietnam_VLeague2.csv`

### WARNING-043 · ST_PLAYED_SPREAD · Zambia_SuperLeague
- Area: `standings`
- Dettaglio: Played min=5, max=9, delta=4; min: Red Arrows; max: Nkana, Nchanga Rangers, Trident.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Zambia_SuperLeague.csv`

## INFO (60)

### INFO-001 · ST_PLAYED_SPREAD · Argentina_PrimeraB
- Area: `standings`
- Dettaglio: Played min=10, max=13, delta=3; min: Flandria, UAI Urquiza, Defensores Unidos, Brown Adrogue, Laferrere, Villa San Carlos, San Martin Burzaco, Argentino de Quilmes, Ituzaingo; max: Deportivo Armenio, Deportivo Camioneros, Comunicaciones.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Argentina_PrimeraB.csv`

### INFO-002 · ST_PLAYED_SPREAD · Argentina_PrimeraNacional
- Area: `standings`
- Dettaglio: Played min=6, max=9, delta=3; min: Chacarita Juniors, Chaco For Ever, Quilmes, San Telmo, Agropecuario, Acassuso, All Boys, San Martin Tucuman, CA Mitre, Central Norte, Almagro, San Martin S.J., Los Andes, Racing Cordoba, Atl. Rafaela, Club A. Guemes, Def. de Belgrano, San Miguel; max: Atletico Atlanta, Tristan Suarez.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Argentina_PrimeraNacional.csv`

### INFO-003 · ST_ODD_TEAMS · Austria_Regionalliga_North
- Area: `standings`
- Dettaglio: Numero squadre dispari: 15.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Austria_Regionalliga_North.csv`

### INFO-004 · ST_ODD_TEAMS · Belgium_ChallengerProLeague
- Area: `standings`
- Dettaglio: Numero squadre dispari: 15.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Belgium_ChallengerProLeague.csv`

### INFO-005 · ST_ODD_TEAMS · Bulgaria_ThirdLeagueNorthEast
- Area: `standings`
- Dettaglio: Numero squadre dispari: 17.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Bulgaria_ThirdLeagueNorthEast.csv`

### INFO-006 · ST_ODD_TEAMS · Bulgaria_ThirdLeagueNorthWest
- Area: `standings`
- Dettaglio: Numero squadre dispari: 13.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Bulgaria_ThirdLeagueNorthWest.csv`

### INFO-007 · ST_PLAYED_SPREAD · Burundi_PrimusLeague
- Area: `standings`
- Dettaglio: Played min=10, max=13, delta=3; min: Inter Star; max: Royal Vision, Muzinga, Musongati, Bumamuru, Never Give Up Academy, Flambeau du Centre, Kayanza, Young Star.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Burundi_PrimusLeague.csv`

### INFO-008 · ST_ODD_TEAMS · Cambogia_CPL
- Area: `standings`
- Dettaglio: Numero squadre dispari: 11.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Cambogia_CPL.csv`

### INFO-009 · ST_PLAYED_SPREAD · Camerun_EliteOne
- Area: `standings`
- Dettaglio: Played min=4, max=7, delta=3; min: Colombe; max: Victoria United.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Camerun_EliteOne.csv`

### INFO-010 · ST_PLAYED_SPREAD · Canada_CanadianPremierLeague
- Area: `standings`
- Dettaglio: Played min=25, max=28, delta=3; min: Vancouver FC, HFX Wanderers, Pacific FC; max: Cavalry, Atl. Ottawa, Supra du Quebec.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Canada_CanadianPremierLeague.csv`

### INFO-011 · ST_ODD_TEAMS · CzechRepublic_4Liga_GroupA
- Area: `standings`
- Dettaglio: Numero squadre dispari: 15.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\CzechRepublic_4Liga_GroupA.csv`

### INFO-012 · ST_PLAYED_SPREAD · CzechRepublic_4Liga_GroupD
- Area: `standings`
- Dettaglio: Played min=12, max=15, delta=3; min: Zdirec n. D.; max: Bohunice, Kurim, Sparta Brno, FS Trebic, Velka Bites, Tasovice, Pelhrimov, Chotebor, Bystrc, Zdar nad Sazavou, Velke Mezirici, Bedrichov.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\CzechRepublic_4Liga_GroupD.csv`

### INFO-013 · ST_ODD_TEAMS · EmiratiArabi_Division1
- Area: `standings`
- Dettaglio: Numero squadre dispari: 15.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\EmiratiArabi_Division1.csv`

### INFO-014 · ST_PLAYED_SPREAD · England_LeagueOne
- Area: `standings`
- Dettaglio: Played min=13, max=16, delta=3; min: Stevenage, Notts County; max: Stockport, Plymouth, Reading, Burton, Wigan.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\England_LeagueOne.csv`

### INFO-015 · ST_PLAYED_SPREAD · England_LeagueTwo
- Area: `standings`
- Dettaglio: Played min=7, max=10, delta=3; min: Crawley; max: Salford, Exeter, Chesterfield, Newport, Accrington, Shrewsbury, Grimsby, Crewe, Tranmere, York, Gillingham FC, Rochdale, Fleetwood, Cheltenham, Swindon, Oldham, Bristol Rovers.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\England_LeagueTwo.csv`

### INFO-016 · ST_PLAYED_SPREAD · England_NPLPremierDivision
- Area: `standings`
- Dettaglio: Played min=17, max=20, delta=3; min: Guiseley; max: Redcar Athletic, Cleethorpes, Warrington Rylands, Stockton, Lancaster, Emley, Whitby, Bamber Bridge, Ilkeston.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\England_NPLPremierDivision.csv`

### INFO-017 · ST_ODD_TEAMS · England_ProfessionalDevelopmentLeague
- Area: `standings`
- Dettaglio: Numero squadre dispari: 17.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\England_ProfessionalDevelopmentLeague.csv`

### INFO-018 · ST_ODD_TEAMS · Estonia_Esiliiga
- Area: `standings`
- Dettaglio: Numero squadre dispari: 11.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Estonia_Esiliiga.csv`

### INFO-019 · ST_ODD_TEAMS · Estonia_Meistriliiga
- Area: `standings`
- Dettaglio: Numero squadre dispari: 11.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Estonia_Meistriliiga.csv`

### INFO-020 · ST_PLAYED_SPREAD · Etiopia_PremierLeague
- Area: `standings`
- Dettaglio: Played min=3, max=6, delta=3; min: Sidama Bunna; max: Negele Arsi Ketema, Bahir Dar Kenema, Mechal, Ethiopia Nigd Bank, Ethio Electric, St. George, Welayta Dicha, Sheger Ketema, Halaba Ketema, Ethiopia Bunna, Adama City.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Etiopia_PremierLeague.csv`

### INFO-021 · ST_PLAYED_SPREAD · Filippine_PFL
- Area: `standings`
- Dettaglio: Played min=5, max=8, delta=3; min: Cebu FC; max: Maharlika, Stallion, Tuloy.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Filippine_PFL.csv`

### INFO-022 · ST_ODD_TEAMS · Finland_Veikkausliiga
- Area: `standings`
- Dettaglio: Numero squadre dispari: 13.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Finland_Veikkausliiga.csv`

### INFO-023 · ST_ODD_TEAMS · Germany_Regionalliga_Bayern
- Area: `standings`
- Dettaglio: Numero squadre dispari: 19.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Germany_Regionalliga_Bayern.csv`

### INFO-024 · ST_PLAYED_SPREAD · Germany_Regionalliga_Bayern
- Area: `standings`
- Dettaglio: Played min=16, max=19, delta=3; min: Bayern 2; max: Memmingen, Buchbach, Illertissen, Norinberga 2, Bayreuth, Augsburg 2, Eichstatt, Schwaben Augsburg, Schweinfurt, Burghausen, Aubstadt, Landsberg.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Germany_Regionalliga_Bayern.csv`

### INFO-025 · ST_PLAYED_SPREAD · Giamaica_PremierLeague
- Area: `standings`
- Dettaglio: Played min=8, max=11, delta=3; min: Mount Pleasant, Portmore; max: Humble Lions.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Giamaica_PremierLeague.csv`

### INFO-026 · ST_ODD_TEAMS · Gibilterra_NationalLeague
- Area: `standings`
- Dettaglio: Numero squadre dispari: 11.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Gibilterra_NationalLeague.csv`

### INFO-027 · ST_ODD_TEAMS · HongKong_PremierLeague
- Area: `standings`
- Dettaglio: Numero squadre dispari: 11.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\HongKong_PremierLeague.csv`

### INFO-028 · ST_ODD_TEAMS · Hungary_NBIIISouthwest
- Area: `standings`
- Dettaglio: Numero squadre dispari: 15.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Hungary_NBIIISouthwest.csv`

### INFO-029 · ST_PLAYED_SPREAD · Iceland_BestaDeildKvenna
- Area: `standings`
- Dettaglio: Played min=20, max=23, delta=3; min: Fram D, Thor/KA D, Vikingur Reykjavik D, Valur D; max: Breidablik D, Hafnarfjordur D, IBV Vestmannaeyjar D, Throttur D, Grindavik/Njardvik D, Stjarnan D.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Iceland_BestaDeildKvenna.csv`

### INFO-030 · ST_ODD_TEAMS · India_ISL
- Area: `standings`
- Dettaglio: Numero squadre dispari: 13.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\India_ISL.csv`

### INFO-031 · ST_PLAYED_SPREAD · Iran_ProLeagueGolfoPersico
- Area: `standings`
- Dettaglio: Played min=10, max=13, delta=3; min: Tractor; max: Sepahan, Persepolis, Foolad, Aluminium Arak, Chadormalu, Peykan, Zob Ahan, Nassaji Mazandaran, Esteghlal Khuzestan.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Iran_ProLeagueGolfoPersico.csv`

### INFO-032 · ST_ODD_TEAMS · Kuwait_Division1
- Area: `standings`
- Dettaglio: Numero squadre dispari: 7.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Kuwait_Division1.csv`

### INFO-033 · ST_ODD_TEAMS · Laos_LaoLeague
- Area: `standings`
- Dettaglio: Numero squadre dispari: 11.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Laos_LaoLeague.csv`

### INFO-034 · ST_ODD_TEAMS · Latvia_Virsliga
- Area: `standings`
- Dettaglio: Numero squadre dispari: 11.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Latvia_Virsliga.csv`

### INFO-035 · ST_ODD_TEAMS · Libano_PremierLeague
- Area: `standings`
- Dettaglio: Numero squadre dispari: 13.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Libano_PremierLeague.csv`

### INFO-036 · ST_ODD_TEAMS · Lithuania_ILyga
- Area: `standings`
- Dettaglio: Numero squadre dispari: 17.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Lithuania_ILyga.csv`

### INFO-037 · ST_ODD_TEAMS · Moldova_Liga1_GroupB
- Area: `standings`
- Dettaglio: Numero squadre dispari: 5.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Moldova_Liga1_GroupB.csv`

### INFO-038 · ST_ODD_TEAMS · Mongolia_PremierLeague
- Area: `standings`
- Dettaglio: Numero squadre dispari: 9.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Mongolia_PremierLeague.csv`

### INFO-039 · ST_PLAYED_SPREAD · Mongolia_PremierLeague
- Area: `standings`
- Dettaglio: Played min=11, max=14, delta=3; min: Khovd, Ulaangom City; max: FC Ulaanbaatar, Central Stallions, Deren, Hunters.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Mongolia_PremierLeague.csv`

### INFO-040 · ST_ODD_TEAMS · Nigeria_NNL
- Area: `standings`
- Dettaglio: Numero squadre dispari: 33.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Nigeria_NNL.csv`

### INFO-041 · ST_PLAYED_SPREAD · Oman_ProfessionalLeague
- Area: `standings`
- Dettaglio: Played min=5, max=8, delta=3; min: Al Nahda, Al Shabab, Al Seeb; max: Saham, Al Msnaa, Dhofar, Sur Club.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Oman_ProfessionalLeague.csv`

### INFO-042 · ST_PLAYED_SPREAD · Slovakia_3Liga_West
- Area: `standings`
- Dettaglio: Played min=12, max=15, delta=3; min: D. Luzna; max: Belusa, Dun. Streda B, FKM Nove Zamky, Myjava, Gabcikovo, MSK Senec, Trencin B, Castkovce, Banik Prievidza, Velke Ludince, Raca, Sala.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Slovakia_3Liga_West.csv`

### INFO-043 · ST_PLAYED_SPREAD · SouthKorea_KLeague1
- Area: `standings`
- Dettaglio: Played min=33, max=36, delta=3; min: Jeju SK, Anyang, Pohang, Gimcheon Sangmu, Bucheon, Gwangju; max: Seoul, Ulsan HD, Daejeon, Incheon, Gangwon, Jeonbuk.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\SouthKorea_KLeague1.csv`

### INFO-044 · ST_ODD_TEAMS · SouthKorea_KLeague2
- Area: `standings`
- Dettaglio: Numero squadre dispari: 17.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\SouthKorea_KLeague2.csv`

### INFO-045 · ST_ODD_TEAMS · Suriname_SML
- Area: `standings`
- Dettaglio: Numero squadre dispari: 11.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Suriname_SML.csv`

### INFO-046 · ST_PLAYED_SPREAD · Suriname_SML
- Area: `standings`
- Dettaglio: Played min=6, max=9, delta=3; min: Inter Moengotapoe; max: Leo Victor.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Suriname_SML.csv`

### INFO-047 · ST_ODD_TEAMS · Sweden_Division2_SodraGotaland
- Area: `standings`
- Dettaglio: Numero squadre dispari: 15.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Sweden_Division2_SodraGotaland.csv`

### INFO-048 · ST_ODD_TEAMS · Turkey_2LigRedGroup
- Area: `standings`
- Dettaglio: Numero squadre dispari: 17.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Turkey_2LigRedGroup.csv`

### INFO-049 · ST_PLAYED_SPREAD · USA_MLS
- Area: `standings`
- Dettaglio: Played min=33, max=36, delta=3; min: Los Angeles Galaxy; max: Inter Miami, Charlotte, Cincinnati, Real Salt Lake.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\USA_MLS.csv`

### INFO-050 · ST_ODD_TEAMS · USA_MLSNextPro_WesternConference_PacificDivision
- Area: `standings`
- Dettaglio: Numero squadre dispari: 3.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\USA_MLSNextPro_WesternConference_PacificDivision.csv`

### INFO-051 · ST_ODD_TEAMS · USA_USLChampionship
- Area: `standings`
- Dettaglio: Numero squadre dispari: 25.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\USA_USLChampionship.csv`

### INFO-052 · ST_ODD_TEAMS · USA_USLLeagueOne
- Area: `standings`
- Dettaglio: Numero squadre dispari: 17.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\USA_USLLeagueOne.csv`

### INFO-053 · ST_ODD_TEAMS · Uganda_BigLeague
- Area: `standings`
- Dettaglio: Numero squadre dispari: 13.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Uganda_BigLeague.csv`

### INFO-054 · ST_PLAYED_SPREAD · Ukraine_DruhaLiga
- Area: `standings`
- Dettaglio: Played min=12, max=15, delta=3; min: Rebel Kyiv; max: Dnister Zalishchyky, Trostyanets, Oleksandriya 2, Dinaz Vyshgorod.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Ukraine_DruhaLiga.csv`

### INFO-055 · ST_PLAYED_SPREAD · Ukraine_PremierLeague
- Area: `standings`
- Dettaglio: Played min=11, max=14, delta=3; min: Kolos Kovalivka; max: Bukovyna.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Ukraine_PremierLeague.csv`

### INFO-056 · ST_PLAYED_SPREAD · Uruguay_SegundaDivision
- Area: `standings`
- Dettaglio: Played min=16, max=19, delta=3; min: Rentistas, Plaza Colonia, Paysandu FC, La Luz, Huracan FC, Miramar, River Plate, Uruguay Montevideo, Cerrito, Tacuarembo; max: Colon, Atenas.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Uruguay_SegundaDivision.csv`

### INFO-057 · ST_ODD_TEAMS · Venezuela_LigaFUTVE2
- Area: `standings`
- Dettaglio: Numero squadre dispari: 17.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Venezuela_LigaFUTVE2.csv`

### INFO-058 · ST_ODD_TEAMS · Vietnam_VLeague2
- Area: `standings`
- Dettaglio: Numero squadre dispari: 15.
- Verifica suggerita: Verificare solo se il formato reale del campionato prevede un numero pari.
- Sorgente: `data\storico\classifiche_calcolate\Vietnam_VLeague2.csv`

### INFO-059 · ST_PLAYED_SPREAD · Wales_CymruNorth
- Area: `standings`
- Dettaglio: Played min=12, max=15, delta=3; min: Gresford, Penrhyncoch; max: Llanuwchllyn, Rhyl.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Wales_CymruNorth.csv`

### INFO-060 · ST_PLAYED_SPREAD · Wales_CymruSouth
- Area: `standings`
- Dettaglio: Played min=12, max=15, delta=3; min: Aberystwyth, Ynyshir Albions, Pontardawe, Newport City, Cardiff Draconians; max: Afan Lido, Llanelli.
- Verifica suggerita: Spread euristico: controllare risultati mancanti, alias, rinvii, fasi a gruppi o formato sbilanciato. Da solo non prova corruzione del dato.
- Sorgente: `data\storico\classifiche_calcolate\Wales_CymruSouth.csv`
