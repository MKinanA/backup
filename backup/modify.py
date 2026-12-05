from argparse import ArgumentParser, _SubParsersAction, Namespace, SUPPRESS
from pathlib import Path
from .delete import execute as delete
from .create import execute as create, parse_prune_keep_last
from .utils.database import database_read, get_or_set
from .utils.expected_exception import expected_exception as expected

def register_subparser(subparsers: _SubParsersAction[ArgumentParser]):
    parser = subparsers.add_parser('modify', help='Modify an existing backup profile.')
    parser.add_argument('name', type=str, help='Name of the existing backup profile to modify.')
    parser.add_argument('--name', dest='new_name', type=str, help='New name of the backup source.')
    parser.add_argument('--source-path', '--source', type=Path, help='New location of the backup source (what you want to back up), can be either a file or a directory (folder).')
    parser.add_argument('--backup-path', '--backup', type=Path, help='New location of the backup destination (where you want the backups stored), must be a directory (duhh).')
    parser.add_argument('--prune-keep-last', '--keep', type=parse_prune_keep_last, help='Set how many backup archives to keep when pruning, either a number or `null`/`all` for keep all.', default=SUPPRESS)
    parser.set_defaults(func=execute)

def execute(args: Namespace):
    profile_name = args.name
    profiles = get_or_set(database_read(), 'profiles', [])
    if not profile_name in (profile['name'] for profile in profiles): raise expected(KeyError(f'Profile "{profile_name}" doesn\'t exist.'))
    profile: dict = profiles[next((index for index in range(len(profiles)) if profiles[index]['name'] == profile_name))]
    source_path = Path(profile['source_path']).expanduser().resolve()
    backup_path = Path(profile['backup_path']).expanduser().resolve()
    prune_keep_last = parse_prune_keep_last(profile['prune_keep_last'])

    modifications = []
    if (new_name := args.new_name) is not None and (new_name != profile_name): modifications.append('name')
    if (new_source_path := args.source_path) is not None and (new_source_path.expanduser().resolve() != source_path): modifications.append('source_path')
    elif new_source_path is None: args.source_path = source_path
    if (new_backup_path := args.backup_path) is not None and (new_backup_path.expanduser().resolve() != backup_path): modifications.append('backup_path')
    elif new_backup_path is None: args.backup_path = backup_path
    if (prune_keep_last_supplied := hasattr(args, 'prune_keep_last')) and (args.prune_keep_last != prune_keep_last): modifications.append('prune_keep_last')
    elif not prune_keep_last_supplied: args.prune_keep_last = prune_keep_last

    if len(modifications) > 0:
        print('> ', end='')
        delete(args, skip_cron_check=True)
        print('> ', end='')
        if 'name' in modifications: args.name = new_name
        create(args)
        print(f'Modified {f'{',' if len(modifications) > 2 else ''} '.join(f'{'and ' if (index >= (len(modifications) - 1)) and (len(modifications) > 1) else ''}`{field}`' for index, field in enumerate(modifications))} of backup profile "{profile_name}".')
    else: print('Nothing changed.')