#!/usr/bin/env sh

# This script performs the initial configuration of Ouitoulía.
# Run this script in the location where your composer.json is.

set -e

enabled_modules=$(drush pm:list --type=module --status=enabled --field=name)
if printf '%s\n' "$enabled_modules" | grep -qx keryx || composer show ouitoulia/keryx >/dev/null 2>&1; then
  printf 'Keryx è presente: interrompo le migrazioni generali. Gestirlo separatamente.\n' >&2
  exit 1
fi

# Lista migrazioni opzionali (impostazione di default)
opzioni="demo menu_opzionali taxonomy_indirizzi_di_studio_infanzia taxonomy_indirizzi_di_studio_primaria taxonomy_indirizzi_di_studio_secondaria_primo_grado taxonomy_indirizzi_di_studio_secondaria_secondo_grado taxonomy_indirizzi_di_studio_universita taxonomy_indirizzi_di_studio_afam taxonomy_materie_infanzia taxonomy_materie_primaria taxonomy_materie_secondaria_primo_grado taxonomy_materie_secondaria_secondo_grado taxonomy_materie_laboratori"

# Controllo se viene passata una lista diversa tramite parametro
if [ $# -ge 1 ]; then
  opzioni=$1
fi

# Funzione per trasformare il nome della migrazione in un formato più leggibile
format_migrazione() {
  migrazione="$1"
  # Rimuovo il prefisso "taxonomy_"
  migrazione="${migrazione#taxonomy_}"

  # Sostituisco "_" con " "
  migrazione=$(echo "$migrazione" | tr '_' ' ')

  if [ "$1" = "demo" ]; then
    migrazione="il $1"
  else
    migrazione="i dati: $migrazione"
  fi
  echo "$migrazione"
}

for opzione in $opzioni; do
  nome_migrazione_formattata=$(format_migrazione "$opzione")

  printf "\nVuoi importare %s? [si/no] (no): " "$nome_migrazione_formattata"
  read -r risposta
  risposta=${risposta:-no}

  case $risposta in
    si|yes|s|y)
      if [ "$opzione" = "demo" ]; then
        drush migrate:import --update --all --execute-dependencies
        drush -y config:set system.site name "Ouitoulía CMS"
        drush -y config:set system.site slogan "Sito web dimostrativo"
        break
      else
        drush migrate:import --update "$opzione" --execute-dependencies
      fi
      ;;
  esac
done

drush -y cron
