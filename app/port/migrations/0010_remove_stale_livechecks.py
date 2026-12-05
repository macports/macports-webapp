from django.db import migrations, models


def remove_stale_livechecks(apps, schema_editor):
    LiveCheck = apps.get_model('port', 'LiveCheck')
    LiveCheck.objects.using(schema_editor.connection.alias).filter(
        updated_at__lt=models.F('port__version_updated_at'),
    ).delete()


class Migration(migrations.Migration):
    dependencies = [('port', '0009_auto_20211025_1054')]
    operations = [migrations.RunPython(remove_stale_livechecks, migrations.RunPython.noop)]
