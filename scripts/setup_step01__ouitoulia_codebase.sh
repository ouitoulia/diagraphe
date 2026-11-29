#!/usr/bin/env sh

# This script install Ouitoulía codebase.
# You can use this script to build your own images as well.

set -e

# composer create ouitoulia/diagraphe:11.4.x-dev --no-install --no-cache

composer require 'drush/drush:^13.8' --no-update
composer install
