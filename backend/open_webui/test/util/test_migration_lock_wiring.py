import re

CONFIG = 'backend/open_webui/config.py'


def read(path: str) -> str:
    with open(path, encoding='utf-8') as f:
        return f.read()


def test_run_migrations_serializes_with_postgres_advisory_lock():
    source = read(CONFIG)

    assert '# fork:migration-lock' in source, 'sentinel missing from config.py'

    # The advisory lock must guard the actual alembic upgrade.
    assert 'pg_advisory_lock' in source
    assert 'pg_advisory_unlock' in source
    assert 'command.upgrade(alembic_cfg' in source

    # The upgrade body is reached only through the locked connection: the
    # `_upgrade` helper is defined first and invoked from inside the lock block.
    upgrade_pos = source.index('command.upgrade(alembic_cfg')
    lock_pos = source.index('pg_advisory_lock')
    unlock_pos = source.index('pg_advisory_unlock')
    assert lock_pos < unlock_pos, 'advisory unlock must follow the lock'
    locked_block = source[lock_pos:unlock_pos]
    assert '_upgrade()' in locked_block, 'upgrade call is not bracketed by the advisory lock'

    # Lock applies only to Postgres deployments; other engines fall through.
    assert "DATABASE_URL.startswith('postgres')" in source


def test_run_migrations_is_deferred_to_bottom_of_config_module():
    """The migration-import-order fork feature defers the call; the lock lives
    inside run_migrations() itself, so both features must stay composed."""
    source = read(CONFIG)

    assert '# fork:migration-import-order' in source

    call_positions = [m.start() for m in re.finditer(r'^\s*run_migrations\(\)\s*$', source, re.M)]
    assert call_positions, 'deferred run_migrations() call missing'

    deferred_call = call_positions[-1]
    definition = source.index('def run_migrations()')
    assert deferred_call > definition, 'run_migrations call is not deferred past its definition'
    assert deferred_call > 30000, 'run_migrations call is not deferred to module bottom'
