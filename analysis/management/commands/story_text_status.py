from django.core.management.base import BaseCommand

from analysis import team_text


class Command(BaseCommand):
    help = "List the Data Story text files (analysis/story_text/) that still have the placeholder or are missing."

    def handle(self, *args, **options):
        states = {chart: team_text.status(chart) for chart in team_text.CHARTS}
        for chart, state in states.items():
            self.stdout.write(f"{state:<12} {chart}.md")
        placeholders = list(states.values()).count("placeholder")
        missing = list(states.values()).count("missing")
        self.stdout.write(f"{placeholders} of {len(states)} files still have the placeholder, {missing} missing.")
