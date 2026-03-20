from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('secmatrix', '0047_alter_pat_token_prefix'),
    ]

    operations = [
        migrations.RunSQL(
            sql="ALTER TABLE secmatrix_personalaccesstoken ALTER COLUMN token_prefix TYPE varchar(20);",
            reverse_sql="ALTER TABLE secmatrix_personalaccesstoken ALTER COLUMN token_prefix TYPE varchar(10);",
        ),
    ]
