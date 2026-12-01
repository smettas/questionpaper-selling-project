from django.core.management.base import BaseCommand, CommandError
from paper_builder.typography import font_status

class Command(BaseCommand):
    help='Verify Bookman Old Style regular and bold TrueType fonts for paper exports.'
    def handle(self,*args,**options):
        result=font_status()
        self.stdout.write('Font directory: '+result['directory'])
        self.stdout.write('PDF font: '+result['pdf_font'])
        if not result['exact']:
            raise CommandError('Install licensed BOOKOS.TTF and BOOKOSB.TTF; set OJAS_BOOKMAN_FONT_DIR. Restart the server after installation.')
        self.stdout.write(self.style.SUCCESS('PASS: Bookman Old Style PDF fonts are registered.'))
