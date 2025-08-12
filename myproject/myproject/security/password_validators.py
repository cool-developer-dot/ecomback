import re
from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _


class ComplexityValidator:
    """Enforce strong password policy: upper, lower, digit, special."""

    def validate(self, password: str, user=None) -> None:
        if len(password) < 12:
            raise ValidationError(_('Password must be at least 12 characters long.'), code='password_too_short')
        if not re.search(r'[A-Z]', password):
            raise ValidationError(_('Password must contain at least one uppercase letter.'), code='password_no_upper')
        if not re.search(r'[a-z]', password):
            raise ValidationError(_('Password must contain at least one lowercase letter.'), code='password_no_lower')
        if not re.search(r'\d', password):
            raise ValidationError(_('Password must contain at least one digit.'), code='password_no_digit')
        if not re.search(r'[^\w\s]', password):
            raise ValidationError(_('Password must contain at least one special character.'), code='password_no_special')

    def get_help_text(self) -> str:
        return _('Your password must be at least 12 characters long and include uppercase, lowercase, digits, and special characters.')

