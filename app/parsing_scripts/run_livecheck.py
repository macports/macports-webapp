import io
import subprocess

from django.db import transaction

from port.models import Port, LiveCheck


def run_livecheck_all():
    for port in Port.objects.all().only('id', 'name', 'version', 'version_updated_at'):
        run_livecheck_port(port)
    return


def run_livecheck_port(port):
    try:
        # The livecheck worker's local ports tree can lag behind the website's index.
        local_version = subprocess.run(
            ['port', '-q', 'info', '--version', '--line', port.name], capture_output=True, encoding='utf-8',
        )
        if local_version.returncode or local_version.stdout.strip() != port.version:
            return

        output = subprocess.run(["port", "livecheck", port.name], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        result = output.stdout.decode('utf-8')
        error = output.stderr.decode('utf-8')
    except OSError:
        return
    _save_livecheck_result(port, io.StringIO(result), io.StringIO(error))


@transaction.atomic
def _save_livecheck_result(port, result_lines, error_lines):
    # A version import may have cleared the result while the check was running.
    checked_port = Port.objects.select_for_update().filter(
        pk=port.pk, version=port.version, version_updated_at=port.version_updated_at,
    )
    if not checked_port.exists():
        return

    # Get or create the Livecheck object and initialise values
    obj, created = LiveCheck.objects.get_or_create(port_id=port.id)
    obj.result = None
    obj.error = None
    obj.has_updates = False

    for line in result_lines:
        if line.startswith(port.name + " seems to"):
            obj.result = line
            obj.has_updates = True

    for line in error_lines:
        if line.startswith("Error:"):
            obj.error = line
    obj.save()
    return
