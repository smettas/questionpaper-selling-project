from django.core.management.base import BaseCommand, CommandError
from paper_builder.typography import font_status

class Command(BaseCommand):
    help='Verify Bookman Old Style regular, bold, italic and bold italic TrueType fonts for paper exports.'
    def handle(self,*args,**options):
        result=font_status()
        self.stdout.write('Font directory: '+result['directory'])
        self.stdout.write('PDF font: '+result['pdf_font'])
        if not result['exact']:
            self.stderr.write(result['error'])
            raise CommandError('Install licensed BOOKOS.TTF, BOOKOSB.TTF, BOOKOSI.TTF and BOOKOSBI.TTF; set OJAS_BOOKMAN_FONT_DIR. Restart the server after installation.')
        self.stdout.write(self.style.SUCCESS('PASS: All four Bookman Old Style PDF fonts are registered; final exports use 11 pt.'))
