#!/usr/bin/env sh

# This script performs the initial configuration of Ouitoulía.
# Run this script in the location where your composer.json is.

set -e

# Keryx segue una procedura separata, non compatibile con questo flusso base.
enabled_modules=$(drush pm:list --type=module --status=enabled --field=name)
if printf '%s\n' "$enabled_modules" | grep -qx keryx || composer show ouitoulia/keryx >/dev/null 2>&1; then
  printf 'Keryx è presente: interrompo la configurazione generale. Gestirlo separatamente.\n' >&2
  exit 1
fi

printf "\n\n-- Installo il tema base ---------------------------------------\n"
drush -y pm:install ajax_loader components big_pipe inline_form_errors \
          responsive_image easy_breadcrumb menu_link_attributes pathauto twig_tweak
drush -y theme:enable bootstrap_italia

printf "\n\n-- Installo Vocabolari, Media gestiti e Configurazione utenti --\n"
# Gli stili in config/optional devono esistere prima della verifica di bibliotheke.
drush -y pm:install bootstrap_italia_image_style
drush -y pm:install bibliotheke
drush -y pm:install lexika prosopon

printf "\n\n-- Installo i campi usati dalle entità Node --------------------\n"
# I tipi Paragraph e gli storage opzionali devono precedere themethla.
drush -y pm:install bootstrap_italia_paragraph \
          bootstrap_italia_paragraph_accordion bootstrap_italia_paragraph_attachments \
          bootstrap_italia_paragraph_callout bootstrap_italia_paragraph_carousel \
          bootstrap_italia_paragraph_citation bootstrap_italia_paragraph_gallery \
          bootstrap_italia_paragraph_hero bootstrap_italia_paragraph_map \
          bootstrap_italia_paragraph_node_reference bootstrap_italia_paragraph_section \
          bootstrap_italia_paragraph_timeline bootstrap_italia_views_carousel \
          bootstrap_italia_text_editor2

# Il profilo minimal non crea node.body; non sovrascrivere uno storage esistente.
# Da Drupal 11.5 il provider di node.body va attivato prima di creare lo storage.
available_modules=$(drush pm:list --type=module --field=name)
if printf '%s\n' "$available_modules" | grep -qx text_with_summary; then
  drush -y pm:install node text text_with_summary
else
  drush -y pm:install node text
fi
drush php:eval '
  if (!\Drupal\field\Entity\FieldStorageConfig::load("node.body")) {
    $path = DRUPAL_ROOT . "/" . \Drupal::service("extension.list.module")->getPath("themethla") . "/config/optional";
    $source = new \Drupal\Core\Config\FileStorage($path);
    $definition = $source->read("field.storage.node.body");
    if ($definition === FALSE) {
      throw new \RuntimeException("Definizione field.storage.node.body di themethla non trovata.");
    }
    \Drupal\field\Entity\FieldStorageConfig::create($definition)->save();
  }
'
drush -y pm:install themethla

printf "\n\n-- Installo il sub-theme ---------------------------------------\n"
drush -y theme:enable skenografia
drush -y config:set system.theme default skenografia
drush -y locale:import it "$(drush drupal:directory)/themes/contrib/skenografia/translations/skenografia.it.po"

drush -y pm:install config
# Fix node_reference module for minimal profile
drush -y config:import --partial --source="$(drush drupal:directory)/themes/contrib/bootstrap_italia/modules/bootstrap_italia_paragraph_node_reference/config/optional"
drush -y config:import --partial --source="$(drush drupal:directory)/themes/contrib/skenografia/config/update/"

printf "\n\n-- Importo i dati obbligatori ----------------------------------\n"
drush -y pm:install sunchronizo
drush migrate:import taxonomy_common_uuid --execute-dependencies
drush migrate:import taxonomy_common --execute-dependencies
drush migrate:import scuola_roles --execute-dependencies
drush migrate:import main_menu --execute-dependencies

printf "\n\n-- Installo Viste, Blocchi e Permessi --------------------------\n"
drush -y pm:install prosis exesti
drush -y config:import --partial --source="$(drush drupal:directory)/modules/contrib/prosis/config/update/"

printf "\n\n-- Installo il modulo di ricerca -------------------------------\n"
# I display obbligatori richiedono i view mode presenti in config/optional.
drush php:eval '
  $path = DRUPAL_ROOT . "/" . \Drupal::service("extension.list.module")->getPath("anazetesis") . "/config/optional";
  $source = new \Drupal\Core\Config\FileStorage($path);
  foreach (["node.search_index", "node.search_result"] as $id) {
    if (!\Drupal\Core\Entity\Entity\EntityViewMode::load($id)) {
      $name = "core.entity_view_mode." . $id;
      $definition = $source->read($name);
      if ($definition === FALSE) {
        throw new \RuntimeException("Definizione " . $name . " di anazetesis non trovata.");
      }
      \Drupal\Core\Entity\Entity\EntityViewMode::create($definition)->save();
    }
  }
'
drush -y pm:install anazetesis

printf "\n\n-- Amministrazione trasparente ed Albo -------------------------\n"
printf "\nVuoi installare Albo e Amministrazione trasparente? [si/no] (no): "
read -r installa_at_ed_albo || installa_at_ed_albo=no
installa_at_ed_albo=${installa_at_ed_albo:-no}

case $installa_at_ed_albo in
  si|yes|s|y)
    composer --no-interaction require 'ouitoulia/keryx:^2'
    drush -y pm:install keryx
    drush -y config:import --partial --source="$(drush drupal:directory)/modules/contrib/keryx/config/update/"
    drush migrate:import amministrazione_trasparente_obblighi --execute-dependencies
    drush migrate:import amministrazione_trasparente_categorie --execute-dependencies
    ;;
esac

drush -y pm:uninstall config
