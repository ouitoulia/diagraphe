# Diagraphè
![GitHub](https://img.shields.io/github/license/ouitoulia/diagraphe?style=for-the-badge)
![GitHub release (latest SemVer)](https://img.shields.io/github/v/release/ouitoulia/diagraphe?sort=semver&style=for-the-badge)
![Packagist Dependency Version](https://img.shields.io/packagist/dependency-v/ouitoulia/diagraphe/drupal/core-recommended?style=for-the-badge)
![Packagist Downloads](https://img.shields.io/packagist/dt/ouitoulia/diagraphe?style=for-the-badge)

[Diagraphè](https://www.grecoantico.com/dizionario-greco-antico.php?lemma=DIAGRAFH100) 
è un modello che installa la distribuzione Drupal Ouitoulía.
Ouitoulía è un CMS modulare che implementa il modello di sito web delle Scuole italiane,
conforme all'architettura dei contenuti e ai requisiti tecnici per il modello Scuole.

Ouitoulía CMS è composto da moduli backend e moduli frontend che implementano rispettivamente
l'architettura dei contenuti e la grafica del sito web scolastico;
inoltre, la parte frontend aggiorna la libreria `boostrap-italia` alla versione 2 
([approfondisci](https://github.com/ouitoulia/skenografia?tab=readme-ov-file#interfaccia-utente-ui)).

Una versione demo di test è disponibile a questo indirizzo: https://test.icmarvasivizzone.edu.it/

## Installazione

Il branch `11.5.x` installa le versioni stabili di Drupal `11.5.*` e le major dei componenti Ouitoulía
dedicate a Drupal 11. La linea Drupal 10 rimane nel branch `10.6.x`.

I vincoli diretti del progetto sono:

| Componente | Vincolo |
| --- | --- |
| anazetesis | `^3` |
| exesti | `^3` |
| prosis | `^3` |
| skenografia | `^3` |
| sunchronizo | `^4` |
| themethla | `^6` |

Themethla richiede a sua volta bibliotheke `^3`, lexika `^4` e prosopon `^5`.

Per installare il CMS Ouitoulía procedi così, in un ambiente compatibile con Drupal 11:

1) Installa il codice:

```shell
$ composer create-project ouitoulia/diagraphe project-name '11.5.x-dev' --no-install
$ cd project-name
$ composer require 'drush/drush:^13.8' --no-update
$ composer install
```
2) Configura Drupal eseguendo [setup_step02](scripts/setup_step02__configure_drupal.sh)
3) Configura Ouitoulía eseguendo [setup_step03](scripts/setup_step03__configure_ouitoulia.sh)
4) Installa i dati facoltativi (materie, indirizzi di studio, ecc) o il demo eseguendo [setup_step04](scripts/setup_step04__import_optional_data.sh)

Con DDEV si può usare [l'installer](scripts/oituolia_ddev_installer.sh), che crea
un progetto `drupal11` con PHP 8.4 e installa la codebase dal branch `11.5.x`:

```bash
bash scripts/oituolia_ddev_installer.sh
```

In alternativa, si può avviare lo script remoto senza clonare il repository:

```bash
bash <(curl -s -H "Cache-Control: no-cache" "https://raw.githubusercontent.com/ouitoulia/diagraphe/11.5.x/scripts/oituolia_ddev_installer.sh")
```

Eseguirlo dalla cartella in cui creare il nuovo progetto. L'installer richiede
il nome del progetto e la password amministrativa, poi propone i dati facoltativi.

Il modulo `keryx` (Albo e Amministrazione trasparente) è facoltativo e non viene
installato automaticamente: lo script 03 propone la versione `^2`, con risposta
predefinita **no**. Rispondendo sì, installa anche le configurazioni e le tassonomie
obbligatorie del modulo. Lo script 04 propone poi il demo, che comprende tutte le
migrazioni disponibili, incluse quelle di keryx se installato.
Per aggiungere manualmente il codice e abilitare il modulo:

```bash
composer require 'ouitoulia/keryx:^2'
drush en keryx -y
drush cr
```

## Aggiornamento

### Passaggio da Drupal 10.6 o 11.4 a Drupal 11.5

Provare il passaggio su una copia di test, con backup di database, file e
configurazione. Eseguire i comandi dalla radice del progetto, nell'ambiente PHP
del sito; con DDEV si possono usare i prefissi `ddev composer` e `ddev drush`.

Se si parte da Drupal 11.4 con le major Ouitoulía e gli asset già aggiornati,
saltare i passaggi 2 e 5.

1. Preparare i vincoli del core senza aggiornare subito i pacchetti.
   Il suffisso `@stable` esclude le versioni di sviluppo, beta e RC del core,
   anche se il progetto ammette dipendenze con stabilità inferiore:

```bash
composer require \
  'drupal/core-composer-scaffold:11.5.*@stable' \
  'drupal/core-project-message:11.5.*@stable' \
  'drupal/core-recommended:11.5.*@stable' \
  --no-update
```

2. Preparare nello stesso modo i vincoli alle nuove major Ouitoulía:

```bash
composer require \
  'ouitoulia/anazetesis:^3' \
  'ouitoulia/exesti:^3' \
  'ouitoulia/prosis:^3' \
  'ouitoulia/skenografia:^3' \
  'ouitoulia/sunchronizo:^4' \
  'ouitoulia/themethla:^6' \
  --no-update
```

3. Se il progetto richiede `drupal/core-dev`, aggiornare anche quel vincolo:

```bash
composer require --dev 'drupal/core-dev:11.5.*@stable' --no-update
```

4. Risolvere insieme i nuovi requisiti aggiornando tutti i pacchetti:

```bash
composer update -W
```

La sequenza `composer require ... --no-update` seguita da `composer update -W`
è stata verificata sull'installazione di test per il passaggio del core a Drupal
11. L'aggiornamento generale permette di aggiornare anche dipendenze come
`drupal/migrate_file`, la cui serie 2.x non è compatibile con Drupal 11.
Sunchronizo 4 richiede già `drupal/migrate_file:^3.0@alpha`: non occorre aggiungerlo
come requisito diretto del progetto.

5. Aggiornare gli asset del tema dopo aver installato la nuova major di
   skenografia:

```bash
composer require 'ouitoulia/skenografia-dist:^3' -W
```

Il primo aggiornamento scarica anche il nuovo `composer.libraries.json` del tema.
Questo secondo passaggio usa il repository aggiornato dell'archivio dist, evitando
di mantenere gli asset della precedente major.

6. Aggiornare il database, ricostruire le cache e verificare il sito:

```bash
drush updb -y
drush cr
drush status
```

Controllare il rapporto di stato e il funzionamento del sito, poi esportare la
configurazione ed esaminare i diff:

```bash
drush cex -y
```

### Aggiornamenti successivi della linea Drupal 11.5

I vincoli `11.5.*@stable` mantengono il core sulle release stabili della linea 11.5;
i vincoli `^` dei
componenti Ouitoulía mantengono ciascuno nella propria major Drupal 11.

```bash
composer update -W
drush updb -y
drush cr
```

### Aggiornamento automatico dell'ambiente di sviluppo

Lo [script di aggiornamento](scripts/utility__upgrade_dev_env.sh) applica i vincoli
di questa linea, aggiorna software, database, configurazioni e dati. Supporta
installazioni stabili Drupal `10.6.*`, `11.4.*` e `11.5.*`, con PHP 8.3 o successivo; richiede la
conferma interattiva prima di modificare il progetto. Non è una procedura di
aggiornamento per la produzione.

Se il core installato è una versione dev o prerelease, lo script si ferma:
il riallineamento a una stabile deve essere pianificato separatamente.

```bash
sh scripts/utility__upgrade_dev_env.sh
```

Con DDEV:

```bash
ddev exec sh scripts/utility__upgrade_dev_env.sh
```

Lo script aggiorna anche la libreria
`ouitoulia/skenografia-dist` alla major 3, senza disinstallare il framework Migrate.

### Verifica degli script

I test usano comandi simulati: non avviano DDEV e non modificano siti o database.

```bash
python3 -m unittest discover -s tests -v
```

## Immagine Docker
Informazioni sulle immagini docker si trovano nel repository https://github.com/ouitoulia/naus-emporos 

## Diagramma delle relazioni tra i Content Type
[Diagramma ER](docs/diagramma-er.svg)
![Diagramma ER](docs/diagramma-er.svg)

## License

Copyright (C) 2023 https://github.com/ouitoulia

This program is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License version 3 as published by the Free Software Foundation.

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General Public License for more details.

Questo è un software libero: puoi ridistribuirlo e/o modificarlo secondo i termini della GNU General Public License versione 3 pubblicata dalla Free Software Foundation.

Questo programma è distribuito nella speranza che possa essere utile, ma SENZA ALCUNA GARANZIA; senza nemmeno la garanzia implicita di COMMERCIABILITÀ o IDONEITÀ PER UNO SCOPO PARTICOLARE. Vedere la GNU General Public License per maggiori dettagli.
