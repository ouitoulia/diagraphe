"""Exercise installer/update workflows with command doubles, without touching a site."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
FAKE = r'''#!/usr/bin/env python3
import json, os, pathlib, sys
name = pathlib.Path(sys.argv[0]).name
args = sys.argv[1:]
with open(os.environ['TEST_LOG'], 'a') as stream:
    stream.write(json.dumps([name, args]) + '\n')
failure = os.environ.get('TEST_FAIL', '')
if failure and failure in name + ' ' + ' '.join(args):
    sys.exit(17)
if name == 'openssl':
    print('ABCDEabc')
elif name == 'php':
    if 'version_compare' in ' '.join(args):
        sys.exit(int(os.environ.get('TEST_OLD_PHP', '0')))
    sys.exit(0 if os.environ.get('TEST_CORE_DEV', '1') == '1' else 1)
elif name == 'composer':
    if args[:2] == ['show', 'ouitoulia/keryx']:
        sys.exit(0 if os.environ.get('TEST_KERYX_PACKAGE') == '1' else 1)
elif name == 'drush':
    if args == ['status', '--field=root'] or args == ['drupal:directory']:
        print(os.environ['TEST_WEB'])
    elif args == ['status', '--field=drupal-version']:
        print(os.environ.get('TEST_DRUPAL', '10.6.23'))
    elif args == ['pm:list', '--type=module', '--field=name']:
        print(os.environ.get('TEST_AVAILABLE', 'node\ntext'))
    elif args and args[0] == 'pm:list':
        print(os.environ.get('TEST_ENABLED', 'config\nsunchronizo\nnode'))
elif name == 'ddev':
    if args and args[0] == 'list':
        pass
    elif args[:2] == ['composer', 'create']:
        project = pathlib.Path.cwd()
        (project / 'web').mkdir(exist_ok=True)
        (project / 'scripts').mkdir(exist_ok=True)
'''


class ScriptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='diagraphe-script-test-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.project = self.root / 'project with spaces'
        self.project.mkdir()
        shutil.copytree(REPO / 'scripts', self.project / 'scripts')
        (self.project / 'composer.json').write_text('{"require-dev":{"drupal/core-dev":"^10.6"}}')
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        for name in ['composer', 'drush', 'php', 'openssl', 'ddev', 'tput']:
            path = self.bin / name
            path.write_text(FAKE)
            path.chmod(0o755)
        self.log = self.root / 'commands.jsonl'
        self.env = dict(os.environ, PATH=str(self.bin) + os.pathsep + os.environ['PATH'],
                        TEST_LOG=str(self.log), TEST_WEB=str(self.project / 'web'))
        for module in ['lexika', 'bibliotheke', 'prosopon', 'themethla', 'exesti', 'sunchronizo', 'prosis', 'anazetesis']:
            for kind in ['install', 'update', 'optional']:
                folder = self.project / 'web/modules/contrib' / module / 'config' / kind
                folder.mkdir(parents=True)
                (folder / 'example.yml').write_text('id: example\n')
        for kind in ['install', 'update']:
            folder = self.project / 'web/themes/contrib/skenografia/config' / kind
            folder.mkdir(parents=True)
            (folder / 'example.yml').write_text('id: example\n')

    def execute(self, script, *args, answers=None, **env):
        interpreter = 'bash' if script == 'oituolia_ddev_installer.sh' else 'sh'
        return subprocess.run([interpreter, str(self.project / 'scripts' / script), *args],
                              cwd=self.project, env=dict(self.env, **env),
                              input=answers if answers is not None else 'ABCDE\n' + 'no\n' * 20,
                              text=True, capture_output=True, timeout=15)

    def commands(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()] if self.log.exists() else []

    def assert_success(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_upgrade_prepares_all_constraints_before_update(self):
        self.assert_success(self.execute('utility__upgrade_dev_env.sh'))
        commands = self.commands()
        composer = [args for name, args in commands if name == 'composer']
        update = next(i for i, args in enumerate(composer) if args and args[0] == 'update')
        required = ['drupal/core-composer-scaffold:11.5.*@stable',
                    'drupal/core-project-message:11.5.*@stable',
                    'drupal/core-recommended:11.5.*@stable', 'ouitoulia/themethla:^6',
                    'ouitoulia/prosis:^3', 'ouitoulia/exesti:^3', 'ouitoulia/skenografia:^3',
                    'ouitoulia/sunchronizo:^4', 'ouitoulia/anazetesis:^3', 'drupal/core-dev:11.5.*@stable']
        for package in required:
            self.assertTrue(any(package in args and '--no-update' in args for args in composer[:update]), package)
        self.assertIn(['require', 'ouitoulia/skenografia-dist:^3', '-W', '--no-cache'], composer)
        self.assertFalse(any('migrate' in args and 'pm:uninstall' in args for name, args in commands))
        self.assertFalse(any('demo' in args or '--all' in args for name, args in commands if name == 'drush' and 'migrate:import' in args))
        self.assertFalse(any('keryx' in arg for name, args in commands for arg in args if not (name == 'composer' and args[:1] == ['show'])))

    def test_upgrade_accepts_existing_drupal_11_without_core_dev(self):
        self.assert_success(self.execute('utility__upgrade_dev_env.sh', TEST_DRUPAL='11.4.14', TEST_CORE_DEV='0'))
        self.assertFalse(any('drupal/core-dev:11.5.*@stable' in args for name, args in self.commands()))

    def test_upgrade_accepts_stable_drupal_115(self):
        self.assert_success(self.execute('utility__upgrade_dev_env.sh', TEST_DRUPAL='11.5.0'))
        self.assertTrue(any('drupal/core-recommended:11.5.*@stable' in args
                            for name, args in self.commands() if name == 'composer'))

    def test_upgrade_preserves_enabled_migration_modules(self):
        self.assert_success(self.execute('utility__upgrade_dev_env.sh'))
        self.assertFalse(any('pm:uninstall' in args for name, args in self.commands()))

    def test_upgrade_only_removes_modules_it_enabled(self):
        self.assert_success(self.execute('utility__upgrade_dev_env.sh', TEST_ENABLED='node'))
        uninstall = [args for name, args in self.commands() if 'pm:uninstall' in args]
        self.assertEqual(uninstall, [['-y', 'pm:uninstall', 'config'], ['-y', 'pm:uninstall', 'sunchronizo']])

    def test_upgrade_guards_fail_before_changes(self):
        scenarios = [dict(TEST_DRUPAL='10.5.9'), dict(TEST_DRUPAL='12.0.0'),
                     dict(TEST_DRUPAL='11.4.15-dev'), dict(TEST_DRUPAL='11.5.1-RC1'), dict(TEST_DRUPAL='11.6.0'),
                     dict(TEST_OLD_PHP='1'), dict(TEST_ENABLED='node\nkeryx'),
                     dict(TEST_KERYX_PACKAGE='1')]
        for scenario in scenarios:
            with self.subTest(scenario=scenario):
                self.log.unlink(missing_ok=True)
                result = self.execute('utility__upgrade_dev_env.sh', **scenario)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(any(name == 'composer' and args[0] in ['require', 'update'] for name, args in self.commands()))
                self.assertFalse(any(name == 'drush' and any(x in args for x in ['updb', 'pm:install', 'config:import', 'migrate:import']) for name, args in self.commands()))

    def test_upgrade_cancel_and_composer_failure_stop(self):
        result = self.execute('utility__upgrade_dev_env.sh', answers='wrong\n')
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(any(name == 'composer' and args[0] == 'require' for name, args in self.commands()))
        self.log.unlink()
        result = self.execute('utility__upgrade_dev_env.sh', TEST_FAIL='composer update')
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(any(name == 'drush' and 'updb' in args for name, args in self.commands()))

    def test_optional_import_uses_supplied_list_without_eval(self):
        result = self.execute('setup_step04__import_optional_data.sh', 'menu_opzionali taxonomy_materie_primaria', answers='yes\nyes\n')
        self.assert_success(result)
        migrations = [args for name, args in self.commands() if name == 'drush' and 'migrate:import' in args]
        self.assertEqual(migrations, [['migrate:import', '--update', 'menu_opzionali', '--execute-dependencies'],
                                     ['migrate:import', '--update', 'taxonomy_materie_primaria', '--execute-dependencies']])

    def test_setup_scripts_refuse_keryx_without_modifications(self):
        for script in ['setup_step03__configure_ouitoulia.sh']:
            for scenario in [dict(TEST_ENABLED='node\nkeryx'), dict(TEST_KERYX_PACKAGE='1')]:
                with self.subTest(script=script, scenario=scenario):
                    self.log.unlink(missing_ok=True)
                    result = self.execute(script, **scenario)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertFalse(any(name == 'drush' and ('pm:install' in args or 'migrate:import' in args) for name, args in self.commands()))

    def test_initial_setup_defaults_to_no_keryx(self):
        for answers in ['', '\n', 'no\n']:
            with self.subTest(answers=answers):
                self.log.unlink(missing_ok=True)
                self.assert_success(self.execute('setup_step03__configure_ouitoulia.sh', answers=answers))
                self.assertFalse(any(name == 'composer' and 'require' in args for name, args in self.commands()))
                self.assertFalse(any('keryx' in args for name, args in self.commands() if name == 'drush'))

    def test_initial_setup_installs_keryx_2_only_after_confirmation(self):
        for answer in ['si', 'yes', 's', 'y']:
            with self.subTest(answer=answer):
                self.log.unlink(missing_ok=True)
                self.assert_success(self.execute('setup_step03__configure_ouitoulia.sh', answers=answer + '\n'))
                commands = self.commands()
                expected = [
                    ['drush', ['-y', 'pm:install', 'anazetesis']],
                    ['composer', ['--no-interaction', 'require', 'ouitoulia/keryx:^2']],
                    ['drush', ['-y', 'pm:install', 'keryx']],
                    ['drush', ['-y', 'config:import', '--partial', '--source=' + str(self.project / 'web/modules/contrib/keryx/config/update') + '/']],
                    ['drush', ['migrate:import', 'amministrazione_trasparente_obblighi', '--execute-dependencies']],
                    ['drush', ['migrate:import', 'amministrazione_trasparente_categorie', '--execute-dependencies']],
                    ['drush', ['-y', 'pm:uninstall', 'config']],
                ]
                positions = [commands.index(command) for command in expected]
                self.assertEqual(positions, sorted(positions))

    def test_keryx_installation_failure_stops_following_steps(self):
        for failure, forbidden in [
                ('composer --no-interaction require', ['-y', 'pm:install', 'keryx']),
                ('pm:install keryx', ['migrate:import', 'amministrazione_trasparente_obblighi', '--execute-dependencies']),
                ('keryx/config/update', ['migrate:import', 'amministrazione_trasparente_obblighi', '--execute-dependencies'])]:
            with self.subTest(failure=failure):
                self.log.unlink(missing_ok=True)
                result = self.execute('setup_step03__configure_ouitoulia.sh', answers='si\n', TEST_FAIL=failure)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn(['drush', forbidden], self.commands())

    def test_optional_demo_runs_with_and_without_keryx_only_on_confirmation(self):
        for enabled in ['node', 'node\nkeryx']:
            for answer in ['si\n', '\n', 'no\n']:
                with self.subTest(enabled=enabled, answer=answer):
                    self.log.unlink(missing_ok=True)
                    result = self.execute('setup_step04__import_optional_data.sh', 'demo',
                                          answers=answer, TEST_ENABLED=enabled, TEST_KERYX_PACKAGE='1')
                    self.assert_success(result)
                    migrations = [args for name, args in self.commands() if name == 'drush' and 'migrate:import' in args]
                    self.assertEqual(migrations, [['migrate:import', '--update', '--all', '--execute-dependencies']] if answer == 'si\n' else [])

    def test_image_styles_install_before_bibliotheke_and_failure_stops_setup(self):
        script = 'setup_step03__configure_ouitoulia.sh'
        self.assert_success(self.execute(script, answers=''))
        commands = self.commands()
        styles = ['drush', ['-y', 'pm:install', 'bootstrap_italia_image_style']]
        media = ['drush', ['-y', 'pm:install', 'bibliotheke']]
        self.assertLess(commands.index(styles), commands.index(media))
        self.log.unlink()
        result = self.execute(script, TEST_FAIL='pm:install bootstrap_italia_image_style')
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn(media, self.commands())

    def test_themethla_prerequisites_install_before_module(self):
        self.assert_success(self.execute('setup_step03__configure_ouitoulia.sh', answers=''))
        commands = self.commands()
        target = commands.index(['drush', ['-y', 'pm:install', 'themethla']])
        prerequisites = next(i for i, (name, args) in enumerate(commands)
                             if name == 'drush' and 'bootstrap_italia_paragraph' in args)
        expected = ['bootstrap_italia_paragraph_' + kind for kind in
                    ['accordion', 'attachments', 'callout', 'carousel', 'citation',
                     'gallery', 'hero', 'map', 'node_reference', 'section', 'timeline']]
        expected += ['bootstrap_italia_views_carousel', 'bootstrap_italia_text_editor2']
        self.assertTrue(set(expected).issubset(commands[prerequisites][1]))
        body = next(i for i, (name, args) in enumerate(commands)
                    if name == 'drush' and args[:1] == ['php:eval'])
        self.assertLess(prerequisites, body)
        self.assertLess(commands.index(['drush', ['-y', 'pm:install', 'node', 'text']]), body)
        self.assertLess(body, target)

    def test_body_provider_before_storage_on_drupal_114_and_115(self):
        for version, extra in [('11.4', []), ('11.5', ['text_with_summary'])]:
            with self.subTest(version=version):
                self.log.unlink(missing_ok=True)
                modules = ['node', 'text'] + extra
                self.assert_success(self.execute('setup_step03__configure_ouitoulia.sh',
                                                 TEST_AVAILABLE='\n'.join(modules)))
                commands = self.commands()
                body = next(i for i, (name, args) in enumerate(commands)
                            if name == 'drush' and args[0] == 'php:eval' and 'node.body' in args[1])
                self.assertLess(commands.index(['drush', ['-y', 'pm:install'] + modules]), body)
                if not extra:
                    self.assertFalse(any('text_with_summary' in args for _, args in commands))

    def test_body_provider_failure_stops_before_storage_creation(self):
        for failure in ['pm:list --type=module --field=name', 'pm:install node text text_with_summary']:
            with self.subTest(failure=failure):
                self.log.unlink(missing_ok=True)
                result = self.execute('setup_step03__configure_ouitoulia.sh',
                                      TEST_AVAILABLE='node\ntext\ntext_with_summary', TEST_FAIL=failure)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(any('php:eval' in args for _, args in self.commands()))

    def test_themethla_prerequisite_failure_stops_installation(self):
        for failure in ['pm:install bootstrap_italia_paragraph', 'drush php:eval']:
            with self.subTest(failure=failure):
                self.log.unlink(missing_ok=True)
                result = self.execute('setup_step03__configure_ouitoulia.sh', TEST_FAIL=failure)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn(['drush', ['-y', 'pm:install', 'themethla']], self.commands())

    def test_search_view_modes_prepare_before_anazetesis(self):
        self.assert_success(self.execute('setup_step03__configure_ouitoulia.sh', answers=''))
        commands = self.commands()
        preparation = next(i for i, (name, args) in enumerate(commands)
                           if name == 'drush' and args[:1] == ['php:eval']
                           and 'node.search_index' in args[1] and 'node.search_result' in args[1])
        self.assertLess(commands.index(['drush', ['-y', 'pm:install', 'themethla']]), preparation)
        self.assertLess(preparation, commands.index(['drush', ['-y', 'pm:install', 'anazetesis']]))

    def test_search_view_mode_preparation_failure_stops_anazetesis(self):
        result = self.execute('setup_step03__configure_ouitoulia.sh', TEST_FAIL='node.search_index')
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn(['drush', ['-y', 'pm:install', 'anazetesis']], self.commands())

    def test_codebase_setup_drush_constraint_and_failure_propagation(self):
        self.assert_success(self.execute('setup_step01__ouitoulia_codebase.sh'))
        self.assertEqual(self.commands(), [['composer', ['require', 'drush/drush:^13.8', '--no-update']], ['composer', ['install']]])
        self.log.unlink()
        result = self.execute('setup_step01__ouitoulia_codebase.sh', TEST_FAIL='composer require')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len(self.commands()), 1)

    def test_drupal_setup_preserves_password_as_one_argument_and_stops(self):
        password = 'a long password with spaces'
        self.assert_success(self.execute('setup_step02__configure_drupal.sh', password))
        self.assertIn('--account-pass=' + password, self.commands()[0][1])
        self.log.unlink()
        result = self.execute('setup_step02__configure_drupal.sh', password, TEST_FAIL='drush -y site:install')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len(self.commands()), 1)

    def test_ddev_installer_uses_new_branch_and_correct_project_type(self):
        result = self.execute('oituolia_ddev_installer.sh', answers='test-school\nlongpassword123\n')
        self.assert_success(result)
        calls = [args for name, args in self.commands() if name == 'ddev']
        self.assertIn(['config', '--project-type=drupal11', '--php-version=8.4', '--docroot=web'], calls)
        self.assertTrue(any(args[:2] == ['composer', 'create'] and 'ouitoulia/diagraphe:11.5.x-dev' in args for args in calls))
        self.assertTrue(any('setup_step03__configure_ouitoulia.sh' in ' '.join(args) for args in calls))
        self.assertTrue(any('setup_step04__import_optional_data.sh' in ' '.join(args) for args in calls))

    def test_ddev_start_failure_stops_before_installing(self):
        result = self.execute('oituolia_ddev_installer.sh', answers='test-school\nlongpassword123\n', TEST_FAIL='ddev start')
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(any(name == 'ddev' and args[:2] == ['composer', 'create'] for name, args in self.commands()))


if __name__ == '__main__':
    unittest.main()
