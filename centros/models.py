from urllib.parse import urlencode

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, RegexValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

# As cores insírense no CSS do escaparate: só se admite formato #rrggbb
validar_cor = RegexValidator(r'^#[0-9a-fA-F]{6}$', _('Introduce unha cor en formato #rrggbb'))

EXTENSIONS_FONTE = ['woff2', 'woff', 'ttf', 'otf']
# Primeiros bytes de cada formato de fonte: evita que se suba outra cousa co nome cambiado
FIRMAS_FONTE = (b'wOF2', b'wOFF', b'\x00\x01\x00\x00', b'OTTO', b'true')
TAMANO_MAXIMO_FONTE = 2 * 1024 * 1024


def validar_fonte(ficheiro):
    # Só se comproban os ficheiros novos, non os que xa estaban gardados
    if getattr(ficheiro, '_committed', False):
        return
    if ficheiro.size > TAMANO_MAXIMO_FONTE:
        raise ValidationError(_('A tipografía non pode ocupar máis de 2 MB.'))
    posicion = ficheiro.tell()
    ficheiro.seek(0)
    cabeceira = ficheiro.read(4)
    ficheiro.seek(posicion)
    if cabeceira not in FIRMAS_FONTE:
        raise ValidationError(_('O ficheiro non é unha tipografía válida (WOFF2, WOFF, TTF ou OTF).'))

FAMILIAS_TIPOGRAFICAS = {
    'sans': 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif',
    'serif': 'Georgia, "Times New Roman", serif',
    'mono': '"Courier New", monospace',
}


class Centro(models.Model):
    class Tipo(models.TextChoices):
        LIBRARIA = 'libraria', _('Libraría')
        BIBLIOTECA = 'biblioteca', _('Biblioteca')

    class Estado(models.TextChoices):
        PENDENTE = 'pendente', _('Pendente')
        ACTIVO = 'activo', _('Activo')
        DESACTIVADO = 'desactivado', _('Desactivado')

    class Tipografia(models.TextChoices):
        SANS = 'sans', _('Sen serifa')
        SERIF = 'serif', _('Con serifa')
        MONO = 'mono', _('Monoespazada')

    nome = models.CharField(_('nome'), max_length=150)
    tipo = models.CharField(_('tipo'), max_length=20, choices=Tipo.choices)
    # Identificador para a URL pública do escaparate: /centro/<slug>/
    slug = models.SlugField(_('slug'), max_length=150, unique=True)
    descricion = models.TextField(_('descrición'), blank=True)
    localizacion = models.CharField(_('localización'), max_length=255, blank=True)
    estado = models.CharField(_('estado'), max_length=20, choices=Estado.choices, default=Estado.PENDENTE)

    # Personalización do escaparate
    logo = models.ImageField(_('logo'), upload_to='logos/', blank=True)
    cor_principal = models.CharField(_('cor principal'), max_length=7, default='#2f5d50', validators=[validar_cor])
    cor_secundaria = models.CharField(_('cor secundaria'), max_length=7, default='#f4efe6', validators=[validar_cor])
    tipografia = models.CharField(_('tipografía'), max_length=10, choices=Tipografia.choices, default=Tipografia.SANS)
    # Tipografías propias (opcionais): a principal para títulos e nome, a secundaria para o texto
    fonte_principal = models.FileField(
        _('tipografía principal'), upload_to='fontes/', blank=True,
        validators=[FileExtensionValidator(EXTENSIONS_FONTE), validar_fonte],
    )
    fonte_secundaria = models.FileField(
        _('tipografía secundaria'), upload_to='fontes/', blank=True,
        validators=[FileExtensionValidator(EXTENSIONS_FONTE), validar_fonte],
    )
    # Imaxe que se amosa á dereita da cabeceira do escaparate
    imaxe_cabeceira = models.ImageField(_('imaxe da cabeceira'), upload_to='cabeceiras/', blank=True)

    # Días que ten o lector para recoller unha reserva
    dias_reserva = models.PositiveSmallIntegerField(_('días para recoller'), default=3)

    # Táboa intermedia USUARIO_CENTRO: un centro pode ter varios administradores
    administradores = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='centros_administrados',
        blank=True,
        verbose_name=_('administradores'),
    )

    creado_en = models.DateTimeField(_('creado en'), auto_now_add=True)

    class Meta:
        verbose_name = _('centro')
        verbose_name_plural = _('centros')
        ordering = ['nome']

    def __str__(self):
        return self.nome

    @property
    def esta_activo(self):
        return self.estado == self.Estado.ACTIVO

    @property
    def familia_tipografica(self):
        return FAMILIAS_TIPOGRAFICAS.get(self.tipografia, FAMILIAS_TIPOGRAFICAS['sans'])

    @property
    def url_mapa(self):
        """Busca da localización en Google Maps."""
        if not self.localizacion:
            return ''
        return 'https://www.google.com/maps/search/?' + urlencode({'api': 1, 'query': self.localizacion})


class Visita(models.Model):
    """Visitas ao escaparate dun centro agregadas por día.

    Só se garda un total diario: nin IP, nin cookies, nin ningún dato da persoa visitante.
    """

    centro = models.ForeignKey(Centro, on_delete=models.CASCADE, related_name='visitas', verbose_name=_('centro'))
    dia = models.DateField(_('día'))
    total = models.PositiveIntegerField(_('total'), default=0)

    class Meta:
        verbose_name = _('visita')
        verbose_name_plural = _('visitas')
        ordering = ['-dia']
        constraints = [
            models.UniqueConstraint(fields=['centro', 'dia'], name='unha_fila_de_visitas_por_centro_e_dia'),
        ]

    def __str__(self):
        return f'{self.centro} · {self.dia}: {self.total}'
