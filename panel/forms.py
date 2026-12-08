from django import forms
from django.core.files.uploadedfile import UploadedFile
from django.utils.translation import gettext_lazy as _

from bambi.forms import BootstrapMixin
from catalogo.models import Exemplar
from centros.models import Centro
from reservas.models import Reserva


class ExemplarForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Exemplar
        fields = ['titulo', 'autoria', 'isbn', 'descricion', 'portada', 'estado']
        widgets = {
            'descricion': forms.Textarea(attrs={'rows': 4}),
            'portada': forms.ClearableFileInput(attrs={'accept': 'image/*'}),
        }
        help_texts = {
            'isbn': _('Opcional. 10 ou 13 díxitos, con ou sen guións.'),
            'portada': _('Opcional. Foto ou imaxe da cuberta do libro, de ata 3 MB; mellor en vertical.'),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        estado = self.fields['estado']
        if self.ten_reserva_aberta():
            # O estado xestiónase desde as reservas mentres haxa unha aberta
            estado.disabled = True
            estado.help_text = _('Este exemplar ten unha reserva ou préstamo en curso; o estado cámbiase desde Reservas.')
        else:
            # «Reservado» só o pon o sistema ao reservar un lector
            estado.choices = [c for c in Exemplar.Estado.choices if c[0] != Exemplar.Estado.RESERVADO]
            estado.help_text = _('«Prestado» permite rexistrar un préstamo feito no mostrador, sen reserva.')

    def ten_reserva_aberta(self):
        if not self.instance.pk:
            return False
        # Reservado, ou prestado a través dunha reserva recollida (pendente de devolución)
        return self.instance.estado == Exemplar.Estado.RESERVADO or (
            self.instance.estado == Exemplar.Estado.PRESTADO
            and self.instance.reservas.filter(estado=Reserva.Estado.RECOLLIDA).exists()
        )

    def clean_isbn(self):
        isbn = self.cleaned_data['isbn'].replace('-', '').replace(' ', '').upper()
        if not isbn:
            return isbn
        valido = (len(isbn) == 13 and isbn.isdigit()) or (
            len(isbn) == 10 and isbn[:9].isdigit() and (isbn[9].isdigit() or isbn[9] == 'X')
        )
        if not valido:
            raise forms.ValidationError(_('O ISBN debe ter 10 ou 13 díxitos.'))
        return isbn

    def clean_portada(self):
        return comprobar_tamano(self.cleaned_data.get('portada'), 3, _('A portada non pode ocupar máis de 3 MB.'))


# Campos de identidade visual: compártenos o alta do superusuario e o panel do centro
CAMPOS_PERSONALIZACION = ['cor_principal', 'cor_secundaria', 'tipografia', 'fonte_principal', 'fonte_secundaria', 'imaxe_cabeceira']

ACEPTA_FONTES = '.woff2,.woff,.ttf,.otf'

WIDGETS_PERSONALIZACION = {
    'cor_principal': forms.TextInput(attrs={'type': 'color', 'class': 'form-control-color'}),
    'cor_secundaria': forms.TextInput(attrs={'type': 'color', 'class': 'form-control-color'}),
    'fonte_principal': forms.ClearableFileInput(attrs={'accept': ACEPTA_FONTES}),
    'fonte_secundaria': forms.ClearableFileInput(attrs={'accept': ACEPTA_FONTES}),
    'imaxe_cabeceira': forms.ClearableFileInput(attrs={'accept': 'image/*'}),
}

LABELS_PERSONALIZACION = {
    'tipografia': _('Tipografía de reserva'),
}

HELP_PERSONALIZACION = {
    'cor_principal': _('Úsase no menú e nos botóns: escolle unha cor escura para que o texto branco se lea ben.'),
    'cor_secundaria': _('Fondo da cabeceira do escaparate: mellor unha cor clara.'),
    'tipografia': _('Úsase se non subes ficheiros de tipografía, e mentres estes se cargan.'),
    'fonte_principal': _('Para o nome do centro e os títulos. Ficheiro WOFF2, WOFF, TTF ou OTF de ata 2 MB; comproba que a súa licenza permite usala na web.'),
    'fonte_secundaria': _('Para o resto do texto do escaparate. Mesmos formatos e límite ca a principal.'),
    'imaxe_cabeceira': _('Imaxe cadrada que aparece á dereita da cabeceira do escaparate; se non é cadrada, recórtase polo centro. Ata 5 MB.'),
}


def comprobar_tamano(ficheiro, megas, mensaxe):
    # Só se comproban os ficheiros novos (non o que xa estaba gardado)
    if isinstance(ficheiro, UploadedFile) and ficheiro.size > megas * 1024 * 1024:
        raise forms.ValidationError(mensaxe)
    return ficheiro


class PersonalizacionMixin:
    def clean_imaxe_cabeceira(self):
        return comprobar_tamano(self.cleaned_data.get('imaxe_cabeceira'), 5, _('A imaxe non pode ocupar máis de 5 MB.'))


class EscaparateForm(PersonalizacionMixin, BootstrapMixin, forms.ModelForm):
    """Datos que o propio centro pode cambiar. Tipo, slug e estado só os cambia o superusuario."""

    class Meta:
        model = Centro
        fields = ['nome', 'descricion', 'localizacion', 'logo', *CAMPOS_PERSONALIZACION, 'dias_reserva']
        widgets = {
            'descricion': forms.Textarea(attrs={'rows': 5}),
            'logo': forms.ClearableFileInput(attrs={'accept': 'image/*'}),
            **WIDGETS_PERSONALIZACION,
        }
        labels = LABELS_PERSONALIZACION
        help_texts = {
            **HELP_PERSONALIZACION,
            'dias_reserva': _('Días que ten o lector para recoller unha reserva (entre 1 e 30).'),
        }

    def clean_dias_reserva(self):
        dias = self.cleaned_data['dias_reserva']
        if not 1 <= dias <= 30:
            raise forms.ValidationError(_('Indica un valor entre 1 e 30 días.'))
        return dias

    def clean_logo(self):
        return comprobar_tamano(self.cleaned_data.get('logo'), 2, _('O logo non pode ocupar máis de 2 MB.'))
