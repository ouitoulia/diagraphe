#!/usr/bin/env sh
################################################################################
#
#  Questo è uno script che aggiorna un ambiente di sviluppo con le ultime modifiche
#  È scontato che tu non lo debba usare in produzione.
#  Ed è anche scontato che possa rompere la tua installazione.
#
#  Uso: posizionati nella root di drupal (dove c'è composer.json)
#  $ ./scripts/utility__upgrade_dev_env.sh
#
#  Author: Pietro Arturo Panetta
#  Site: https://www.drupal.org/u/arturopanetta
#  Copyright: @arturu 2024
#  License: AGPL-3.0-only
#
################################################################################

# Linea Drupal 11.4: aggiornamento da Drupal 10.6 oppure della linea 11.4.
set -eu

for tool in composer drush php; do
  command -v "$tool" >/dev/null 2>&1 || { printf 'Comando necessario non disponibile: %s\n' "$tool" >&2; exit 1; }
done

php -r 'exit(version_compare(PHP_VERSION, "8.3.0", ">=") ? 0 : 1);' || {
  printf 'Drupal 11 richiede PHP 8.3 o successivo.\n' >&2
  exit 1
}

current_path=$(pwd)
drupal_dir=$(drush status --field=root)
composer_dir=$(dirname "$drupal_dir")
cd "$composer_dir"
[ -f composer.json ] || { printf 'composer.json non trovato.\n' >&2; exit 1; }

drupal_version=$(drush status --field=drupal-version)
case "$drupal_version" in
  *-*) printf 'Lo script richiede un core stabile; versione rilevata: %s. Pianificare separatamente il riallineamento dalle versioni dev o prerelease.\n' "$drupal_version" >&2; exit 1 ;;
  10.6.*|11.4.*) ;;
  *) printf 'Questo script supporta Drupal 10.6 e 11.4; versione rilevata: %s\n' "$drupal_version" >&2; exit 1 ;;
esac

enabled_modules=$(drush pm:list --type=module --status=enabled --field=name)
if printf '%s\n' "$enabled_modules" | grep -qx keryx || composer show ouitoulia/keryx >/dev/null 2>&1; then
  printf 'Keryx è presente: aggiornamento generale bloccato. Gestirlo separatamente.\n' >&2
  exit 1
fi
stato_config=disabled
stato_sunchronizo=disabled
if printf '%s\n' "$enabled_modules" | grep -qx config; then stato_config=enabled; fi
if printf '%s\n' "$enabled_modules" | grep -qx sunchronizo; then stato_sunchronizo=enabled; fi

random_string=$(openssl rand -base64 6 | tr -dc 'a-zA-Z0-9' | head -c 5)
printf '\n\nLa stringa da ricopiare: %s\n' "$random_string"
printf '\nSei sicuro di voler eseguire lo script? Inserisci la stringa mostrata sopra per confermare: '
read -r user_input
[ "$user_input" = "$random_string" ] || { printf 'La stringa non corrisponde. Non faccio nulla ed esco.\n'; exit 1; }

printf '\n\n-- Preparo i vincoli Drupal 11.4 e le nuove major Ouitoulía --\n'
composer require \
  'drupal/core-composer-scaffold:11.4.*@stable' \
  'drupal/core-project-message:11.4.*@stable' \
  'drupal/core-recommended:11.4.*@stable' \
  --no-update
composer require \
  'drush/drush:^13.8' \
  'ouitoulia/anazetesis:^3' \
  'ouitoulia/exesti:^3' \
  'ouitoulia/prosis:^3' \
  'ouitoulia/skenografia:^3' \
  'ouitoulia/sunchronizo:^4' \
  'ouitoulia/themethla:^6' \
  --no-update
if php -r '$p = json_decode(file_get_contents("composer.json"), true, 512, JSON_THROW_ON_ERROR); exit(isset($p["require-dev"]["drupal/core-dev"]) ? 0 : 1);'; then
  composer require --dev 'drupal/core-dev:11.4.*@stable' --no-update
fi

printf '\n\n-- Aggiorno il software e le librerie del tema --\n'
composer update -W --no-cache
# Il primo passaggio aggiorna anche composer.libraries.json del tema.
# Il secondo legge il nuovo repository del pacchetto dist dalla versione 3.x.
composer require 'ouitoulia/skenografia-dist:^3' -W --no-cache

drush -y updb
drush cr

# Le directory optional/update non sono presenti in tutti i moduli.
import_config_dir() {
  if [ -d "$1" ] && [ -n "$(find "$1" -maxdepth 1 -type f -name '*.yml' -print -quit)" ]; then
    drush -y config:import --partial --source="$1"
  fi
}

if [ "$stato_config" != enabled ]; then drush -y pm:install config; fi
printf '\n\n-- Aggiorno le configurazioni di base --\n'
for module in lexika bibliotheke prosopon themethla exesti; do
  import_config_dir "$drupal_dir/modules/contrib/$module/config/install"
  import_config_dir "$drupal_dir/modules/contrib/$module/config/update"
done

drush pathauto:aliases-generate update all

# Aggiorna le definizioni senza disinstallare migrate e i moduli che ne dipendono.
if [ "$stato_sunchronizo" != enabled ]; then drush -y pm:install sunchronizo; fi
import_config_dir "$drupal_dir/modules/contrib/sunchronizo/config/install"
drush cr

printf '\n\n-- Aggiorno i dati obbligatori --\n'
for migration in taxonomy_common_uuid taxonomy_common scuola_roles main_menu; do
  drush migrate:import --update "$migration" --execute-dependencies
done

printf '\n\n-- Aggiorno prosis e skenografia --\n'
for directory in \
  "$drupal_dir/modules/contrib/prosis/config/install" \
  "$drupal_dir/modules/contrib/prosis/config/update" \
  "$drupal_dir/themes/contrib/skenografia/config/install" \
  "$drupal_dir/themes/contrib/skenografia/config/update"; do
  import_config_dir "$directory"
done
drush -y updb
drush cr

printf '\n\n-- Aggiorno i dati facoltativi --\n'
dati_da_aggiornare="menu_opzionali taxonomy_indirizzi_di_studio_infanzia taxonomy_indirizzi_di_studio_primaria taxonomy_indirizzi_di_studio_secondaria_primo_grado taxonomy_indirizzi_di_studio_secondaria_secondo_grado taxonomy_indirizzi_di_studio_universita taxonomy_indirizzi_di_studio_afam taxonomy_materie_infanzia taxonomy_materie_primaria taxonomy_materie_secondaria_primo_grado taxonomy_materie_secondaria_secondo_grado taxonomy_materie_laboratori"
sh "$composer_dir/scripts/setup_step04__import_optional_data.sh" "$dati_da_aggiornare"

printf '\n\n-- Aggiorno la ricerca --\n'
import_config_dir "$drupal_dir/modules/contrib/anazetesis/config/install"
import_config_dir "$drupal_dir/modules/contrib/anazetesis/config/optional"
drush cr
drush cron -y

printf '\n\n-- Ripristino lo stato dei moduli temporanei --\n'
if [ "$stato_config" = disabled ]; then drush -y pm:uninstall config; fi
if [ "$stato_sunchronizo" = disabled ]; then drush -y pm:uninstall sunchronizo; fi

cd "$current_path"
printf '\n\n-- Aggiornamento concluso. --\n\n'
