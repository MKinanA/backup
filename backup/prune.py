from argparse import ArgumentParser, _SubParsersAction, Namespace
from pathlib import Path
from hashlib import file_digest as hash
from datetime import datetime
from .validate import validate_profile
from .check import BACKUP_ARCHIVE_HASH_ALGORITHM, parse_backup_name, scan_backups
from .utils.database import database_read, get_or_set
from .utils.expected_exception import expected_exception as expected

def register_subparser(subparsers: _SubParsersAction[ArgumentParser]):
    parser = subparsers.add_parser('prune', help='Delete older backup archives while keeping a number of the latest ones as configured in `prune_keep_last` of the profile.')
    parser.add_argument('name', type=str, help='Name of the backup profile.')
    parser.set_defaults(func=execute)

def execute(args: Namespace):
    profile_name = args.name
    profiles = get_or_set(database_read(), 'profiles', [])
    if not profile_name in (profile['name'] for profile in profiles): raise expected(KeyError(f'Profile "{profile_name}" doesn\'t exist.'))
    profile: dict = profiles[next((index for index in range(len(profiles)) if profiles[index]['name'] == profile_name))]

    keep_last: int | None = profile['prune_keep_last']
    if keep_last == None:
        print('`prune_keep_last` is set to `null`, which means to keep all. Nothing to prune.')
        return
    print(f'Pruning old backups while keeping the last intact {keep_last}.')

    pruned = 0
    _, backup_archives = scan_backups(profile)
    backup_archives.sort(key=lambda backup_archive: backup_archive['timestamp'], reverse=True)
    for backup_archive in backup_archives:
        if keep_last > 0:
            print(f'> {'Keeping' if backup_archive['checksum_match'] else 'Skipping'} {backup_archive['path'].name}.')
            if backup_archive['checksum_match']: keep_last -= 1
        else:
            print(f'> Deleting {backup_archive['path'].name}.')
            backup_archive['path'].unlink(missing_ok=True)
    print('Done.')