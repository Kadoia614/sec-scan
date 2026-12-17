import unittest

from matrix.secret_key import resolve_secret_key

VALID = "aB3$xY9!qW7#eR5&tZ2*uI8(oP4)sD6-fG1_hJ0=kL9;mN8:bV7,cX6."
OTHER_VALID = "Zx9!Qw8@Er7#Ty6$Ui5%Op4^As3&Df2*Gh1(Jk0)Lz9;Xc8:Vb7,Nm6."


class ResolveSecretKeyTests(unittest.TestCase):
    def test_accepts_a_long_random_key(self):
        self.assertEqual(resolve_secret_key(VALID), VALID)

    def test_os_env_wins_over_dotenv(self):
        self.assertEqual(resolve_secret_key(VALID, OTHER_VALID), VALID)

    def test_blank_candidates_fall_through(self):
        self.assertEqual(resolve_secret_key(None, "", "  ", VALID), VALID)

    def test_missing_key_is_refused(self):
        for candidates in [(), (None,), ("",), (None, "  ")]:
            with self.subTest(candidates=candidates):
                with self.assertRaises(ValueError):
                    resolve_secret_key(*candidates)

    def test_known_public_keys_are_refused(self):
        for value in [
            # Old hardcoded fallback from settings.py.
            "django-insecure-pk+@s=gxiu_v_z!a@8(b0d6l!j28amk_@)jg54f8le^ma99pfy",
            # Placeholder shipped in .env.example.
            "troque-por-uma-chave-secreta-longa-e-aleatoria",
            # Any other django-insecure- development key.
            "django-insecure-" + "x" * 60,
        ]:
            with self.subTest(value=value[:20]):
                with self.assertRaises(ValueError):
                    resolve_secret_key(value)

    def test_insecure_winner_does_not_fall_back(self):
        # A placeholder in the winning source must fail loudly instead of
        # silently using the valid value from the next source.
        with self.assertRaises(ValueError):
            resolve_secret_key(
                "troque-por-uma-chave-secreta-longa-e-aleatoria", VALID
            )

    def test_short_or_low_entropy_keys_are_refused(self):
        for value in ["short", "a" * 49, "ab" * 40]:
            with self.subTest(value=value[:20]):
                with self.assertRaises(ValueError):
                    resolve_secret_key(value)

    def test_error_never_echoes_the_value(self):
        with self.assertRaises(ValueError) as ctx:
            resolve_secret_key("troque-por-uma-chave-secreta-longa-e-aleatoria")
        self.assertNotIn("troque-por", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
