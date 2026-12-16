# Widen PptxPlaceholderMapping.placeholder_idx to BigInteger.
#
# PowerPoint placeholder idx is an OOXML unsignedInt (<p:ph idx="...">), which
# can be up to 4294967295 (0xFFFFFFFF). That exceeds the Postgres `integer`
# range and raised "integer out of range" when parsing such templates.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('secmatrix', '0086_user_language'),
    ]

    operations = [
        migrations.AlterField(
            model_name='pptxplaceholdermapping',
            name='placeholder_idx',
            field=models.BigIntegerField(),
        ),
    ]
