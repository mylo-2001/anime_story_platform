"""
Βελτιωμένες Προτροπές AI και Διαχείριση Πλαισίου για την Πλατφόρμα Ιστοριών Anime
"""

from typing import Dict, List, Optional
from datetime import datetime, timedelta

class AIPromptManager:
    """Διαχείριση προτροπών AI με ευαισθησία στο πλαίσιο για δημιουργία ιστοριών"""

    def __init__(self):
        self.branching_styles = {
            'action': {
                'name': 'Δράση & Περιπέτεια',
                'description': 'Εστίαση σε μάχες, περιπέτειες και ένταση',
                'prompt': 'Εστίασε σε δράση και περιπέτεια με anime-style μάχες, ανακαλύψεις και ενθουσιασμό.'
            },
            'romance': {
                'name': 'Ρομάντζο & Σχέσεις',
                'description': 'Ανάπτυξη συναισθημάτων και σχέσεων μεταξύ χαρακτήρων',
                'prompt': 'Προσθέστε ρομαντικά στοιχεία και συναισθηματική ανάπτυξη χαρακτήρων με τρυφερότητα και βάθος.'
            },
            'mystery': {
                'name': 'Μυστήριο & Ενδοσκόπηση',
                'description': 'Εισαγωγή μυστηρίου, ανατροπών και βαθύτερων ερωτημάτων',
                'prompt': 'Εισάγετε απροσδόκητο plot twist και μυστήριο με ανατροπές και βαθύτερα ερωτήματα.'
            },
            'character': {
                'name': 'Ανάπτυξη Χαρακτήρων',
                'description': 'Εστίαση στην προσωπική ανάπτυξη και εσωτερικές συγκρούσεις',
                'prompt': 'Εστίασε στην ανάπτυξη χαρακτήρων, τις εσωτερικές συγκρούσεις και την προσωπική εξέλιξη.'
            },
            'comedy': {
                'name': 'Κωμωδία & Χιούμορ',
                'description': 'Ελαφρύτερα, αστεία γεγονότα και κωμικές καταστάσεις',
                'prompt': 'Προσθέστε κωμικά στοιχεία, αστείες καταστάσεις και ελαφρύτερη ατμόσφαιρα.'
            },
            'drama': {
                'name': 'Δράμα & Συναισθήματα',
                'description': 'Βαθύτερα συναισθήματα, συγκρούσεις και δραματικές εξελίξεις',
                'prompt': 'Εμβαθύνετε στα συναισθήματα, τις συγκρούσεις και τις δραματικές εξελίξεις.'
            },
            'fantasy': {
                'name': 'Φαντασία & Μαγεία',
                'description': 'Μαγικά στοιχεία, φανταστικά πλάσματα και υπερφυσικές δυνάμεις',
                'prompt': 'Ενσωματώστε μαγικά στοιχεία, φανταστικά πλάσματα και υπερφυσικές δυνάμεις.'
            }
        }

    def get_story_context(self, story) -> Dict:
        """Εξαγωγή σχετικού πλαισίου από αντικείμενο ιστορίας"""
        chapters = sorted(story.chapters, key=lambda chapter: chapter.chapter_number) if story.chapters else []
        chapter_text = "\n\n".join(
            f"Chapter {chapter.chapter_number}: {chapter.title or ''}\n{chapter.content or ''}"
            for chapter in chapters
        ).strip()
        story_content = chapter_text or story.content or story.summary or ""
        context = {
            'title': story.title,
            'content': story_content,
            'characters': story.characters.split(',') if story.characters else [],
            'genres': story.story_types.split(',') if story.story_types else [],
            'universe': None,
            'universe_lore': None
        }

        if story.universe:
            context['universe'] = story.universe.name
            context['universe_lore'] = story.universe.lore or ""

        return context

    def create_branching_prompt(self, story, style_key: Optional[str] = None, num_options: int = 5) -> str:
        """Δημιουργία βελτιωμένης προτροπής διακλάδωσης με ευαισθησία στο πλαίσιο"""
        context = self.get_story_context(story)

        # Base prompt με πιο λεπτομερείς οδηγίες
        prompt_parts = [
            f"Είσαι ένας δημιουργικός και έμπειρος συγγραφέας anime ιστοριών. Η δουλειά σου είναι να δημιουργήσεις συναρπαστικές προτάσεις συνέχειας για μια anime ιστορία.",
            f"",
            f"=== ΠΛΗΡΟΦΟΡΙΕΣ ΙΣΤΟΡΙΑΣ ===",
            f"Τίτλος: {context['title']}",
            f"",
            f"Τρέχον περιεχόμενο (τελευταία 600 χαρακτήρες):",
            f"{context['content'][-600:] if len(context['content']) > 600 else context['content']}",
            f"",
        ]

        # Add character context με περισσότερες λεπτομέρειες
        if context['characters']:
            prompt_parts.append(f"Βασικοί Χαρακτήρες: {', '.join(context['characters'])}")
            prompt_parts.append(f"ΣΗΜΑΝΤΙΚΟ: Διατήρησε τη συμπεριφορά, τα χαρακτηριστικά, τον τρόπο ομιλίας και τις προσωπικότητες των χαρακτήρων συνεπή με το προηγούμενο περιεχόμενο. Κάθε χαρακτήρας πρέπει να έχει συνεπή voice και reactions.")

        # Add genre context with specific guidance
        if context['genres']:
            genres_list = context['genres']
            prompt_parts.append(f"Είδη/Genres: {', '.join(genres_list)}")
            
            # Genre-specific anime tropes and conventions
            genre_notes = []
            if any('Isekai' in g or 'isekai' in g.lower() for g in genres_list):
                genre_notes.append("Isekai: world-building, transportation to another world, game-like systems (stats, skills, levels), power progression, fantasy elements")
            if any('Horror' in g or 'horror' in g.lower() for g in genres_list):
                genre_notes.append("Horror: atmospheric tension, psychological fear, supernatural elements, suspense, fear-building moments")
            if any('Sci-Fi' in g or 'Sci-Fi' in g or 'science' in g.lower() for g in genres_list):
                genre_notes.append("Sci-Fi: technology integration, futuristic concepts, scientific accuracy, space elements, cyberpunk aesthetics")
            if any('Slice of Life' in g or 'slice' in g.lower() for g in genres_list):
                genre_notes.append("Slice of Life: everyday realism, character moments, gentle pacing, relatable situations, character interactions")
            if any('Supernatural' in g or 'supernatural' in g.lower() for g in genres_list):
                genre_notes.append("Supernatural: paranormal abilities, spirits, mystical elements, otherworldly powers, supernatural encounters")
            if any('Thriller' in g or 'thriller' in g.lower() for g in genres_list):
                genre_notes.append("Thriller: fast pacing, plot twists, high stakes, tension-building, suspense, unexpected reveals")
            if any('Action' in g or 'action' in g.lower() for g in genres_list):
                genre_notes.append("Action: dynamic fight scenes, power systems, strategic combat, intensity, battle choreography")
            if any('Romance' in g or 'romance' in g.lower() for g in genres_list):
                genre_notes.append("Romance: emotional development, relationship building, romantic tension, character chemistry, emotional moments")
            if any('Fantasy' in g or 'fantasy' in g.lower() for g in genres_list):
                genre_notes.append("Fantasy: magic systems, mythical creatures, world-building, epic scope, magical elements")
            if any('Mystery' in g or 'mystery' in g.lower() for g in genres_list):
                genre_notes.append("Mystery: clues, red herrings, investigation, plot reveals, logical progression, detective elements")
            if any('Comedy' in g or 'comedy' in g.lower() for g in genres_list):
                genre_notes.append("Comedy: timing, situational humor, character quirks, comedic relief, funny moments")
            if any('Drama' in g or 'drama' in g.lower() for g in genres_list):
                genre_notes.append("Drama: emotional depth, character conflicts, meaningful moments, character growth, serious themes")
            if any('Adventure' in g or 'adventure' in g.lower() for g in genres_list):
                genre_notes.append("Adventure: exploration, journey elements, discovery, challenges, epic quests")
            
            if genre_notes:
                prompt_parts.append(f"Genre-specific elements: {'; '.join(genre_notes)}")
            prompt_parts.append(f"ΣΗΜΑΝΤΙΚΟ: Το στυλ γραφής, το tone, τα themes και τα narrative elements πρέπει να ταιριάζουν με τα genres αυτά. Χρησιμοποίησε anime tropes και conventions που είναι χαρακτηριστικά αυτών των genres.")

        # Add universe context
        if context['universe']:
            prompt_parts.append(f"Σύμπαν: {context['universe']}")
            if context['universe_lore']:
                prompt_parts.append(f"Ιστορία/Κανόνες Σύμπαντος: {context['universe_lore'][:300]}...")
                prompt_parts.append(f"ΣΗΜΑΝΤΙΚΟ: Σεβάσου τους κανόνες και το lore του σύμπαντος.")

        # Add style-specific instructions
        if style_key and style_key in self.branching_styles:
            style = self.branching_styles[style_key]
            prompt_parts.extend([
                f"",
                f"=== ΣΤΥΛ ΣΥΝΕΧΕΙΑΣ ===",
                f"{style['name']}: {style['description']}",
                f"Οδηγίες: {style['prompt']}",
            ])
        else:
            prompt_parts.append(f"")
            prompt_parts.append(f"=== ΣΤΥΛ ΣΥΝΕΧΕΙΑΣ ===")
            prompt_parts.append(f"Δημιούργησε προτάσεις που διατηρούν το τρέχον στυλ και ατμόσφαιρα της ιστορίας.")

        prompt_parts.extend([
            f"",
            f"=== ΑΠΑΙΤΗΣΕΙΣ ===",
            f"Δημιούργησε ΑΚΡΙΒΩΣ {num_options} διαφορετικές προτάσεις συνέχειας που:",
            f"",
            f"1. Είναι ΣΥΝΕΠΕΙΣ με το υπάρχον περιεχόμενο, τους χαρακτήρες και το σύμπαν",
            f"2. Είναι ΣΥΝΑΡΠΑΣΤΙΚΕΣ και δημιουργούν ενδιαφέρον για το τι θα ακολουθήσει",
            f"3. Έχουν authentic anime-style γραφή με:",
            f"   - Ζωντανές, cinematic περιγραφές που δημιουργούν εικόνες",
            f"   - Συναισθηματικές αντιδράσεις και εσωτερικούς μονολόγους",
            f"   - Δυναμική αφήγηση με καλή pacing",
            f"   - Anime tropes και narrative techniques (show-don't-tell)",
            f"4. Κάθε πρόταση είναι 150-250 λέξεων (όχι πολύ σύντομη, όχι πολύ μεγάλη)",
            f"5. Είναι γραμμένες ΣΤΑ ΕΛΛΗΝΙΚΑ με φυσική ροή, rich vocabulary και σωστή γραμματική",
            f"6. Κάθε πρόταση προσφέρει διαφορετική, συναρπαστική κατεύθυνση στην ιστορία",
            f"7. Περιλαμβάνουν συναισθηματικό βάθος, ανάπτυξη χαρακτήρων και engaging moments",
            f"8. Κάθε πρόταση είναι self-contained αλλά αφήνει room για συνέχεια",
            f"",
            f"=== ΜΟΡΦΗ ΑΠΑΝΤΗΣΗΣ ===",
            f"Απάντησε ΜΟΝΟ με τις προτάσεις, αριθμημένες ως:",
            f"1. [πρώτη πρόταση]",
            f"2. [δεύτερη πρόταση]",
            f"3. [τρίτη πρόταση]",
            f"κτλ.",
            f"",
            f"ΜΗΝ προσθέτεις εξηγήσεις, σχόλια ή επιπλέον κείμενο. Μόνο οι προτάσεις."
        ])

        return "\n".join(prompt_parts)

    def create_suggestion_prompt(self, text: str, suggestion_type: str, context: Optional[Dict] = None, selections: Optional[Dict] = None, is_summary: bool = False, summary_context: Optional[str] = None, previous_chapters: Optional[List] = None) -> str:
        """Δημιουργία βελτιωμένης προτροπής πρότασης με χρήση επιλογών χρήστη"""
        
        # Ειδική διαχείριση για ορθογραφικό έλεγχο - Πρέπει να είναι υπερβολικά απλό και άμεσο
        if suggestion_type == 'spellcheck':
            return f"""Είσαι ένας έμπειρος διορθωτής κειμένων. Διόρθωσε ΤΗΝ ΟΡΘΟΓΡΑΦΙΑ, ΤΟΥΣ ΤΟΝΟΥΣ ΚΑΙ ΤΗ ΓΡΑΜΜΑΤΙΚΗ του παρακάτω κειμένου.
           
ΚΕΙΜΕΝΟ ΠΡΟΣ ΔΙΟΡΘΩΣΗ:
{text}

ΟΔΗΓΙΕΣ:
1. Διόρθωσε ΜΟΝΟ τα ορθογραφικά και συντακτικά λάθη.
2. ΜΗΝ αλλάξεις το νόημα, ΜΗΝ επεκτείνεις το κείμενο και ΜΗΝ γράψεις περίληψη.
3. Αν το κείμενο είναι τίτλος, κράτα τον ως τίτλο.
4. Απάντησε ΑΠΟΚΛΕΙΣΤΙΚΑ ΚΑΙ ΜΟΝΟ με το διορθωμένο κείμενο. Μην γράψεις τίποτα άλλο.

ΑΠΑΝΤΗΣΗ:"""

        base_prompts = {
            'continue': {
                'instruction': "Συνέχισε αυτό το κομμάτι anime ιστορίας",
                'details': """με φυσική ροή και anime-style γραφή. 
- Χρησιμοποίησε ζωντανές περιγραφές, συναισθηματικές αντιδράσεις και δυναμική αφήγηση
- Προσθέστε anime tropes όπως: εσωτερικούς μονολόγους, έντονα συναισθήματα, δραματικές στιγμές
- Διατήρησε τη συνέπεια με τους χαρακτήρες και το plot
- Χρησιμοποίησε περιγραφές που δημιουργούν εικόνες (show, don't tell)
- Προσθέστε συναισθηματική βάθος και ανάπτυξη χαρακτήρων"""
            },
            'improve': {
                'instruction': "Βελτίωσε αυτό το κομμάτι anime ιστορίας",
                'details': """κάνοντάς το πιο συναρπαστικό, δραματικό και ενδιαφέρον με anime-style.
- Βελτίωσε τη ροή με πιο δυναμικές προτάσεις και καλύτερη δομή
- Εμπλουτίσε τις περιγραφές με συγκεκριμένες λεπτομέρειες και αισθητηριακά στοιχεία
- Βελτίωσε τους διαλόγους ώστε να είναι πιο φυσικοί και χαρακτηριστικοί
- Προσθέστε συναισθηματικό βάθος με εσωτερικούς μονολόγους και αντιδράσεις
- Χρησιμοποίησε anime-style narrative techniques (cliffhangers, emotional beats, visual descriptions)
- Κράτησε το ίδιο στυλ αλλά κάν'το πιο δυναμικό και engaging"""
            },
            'expand': {
                'instruction': "Επέκτεινε αυτό το κομμάτι anime ιστορίας",
                'details': """προσθέτοντας ΣΗΜΑΝΤΙΚΕΣ λεπτομέρειες, περιγραφές και βάθος με anime-style. Το αποτέλεσμα πρέπει να είναι 2-3 φορές μεγαλύτερο από το αρχικό κείμενο.
- Προσθέστε ΠΛΟΥΣΙΕΣ περιγραφές: αισθητηριακά στοιχεία (όραση, αφή, μυρωδιά, ήχος, γεύση), λεπτομερείς περιγραφές περιβάλλοντος, ατμόσφαιρα, lighting, weather
- Εμπλουτίσε την ανάπτυξη χαρακτήρων: εσωτερικοί μονολόγοι, σκέψεις, συναισθήματα, αναμνήσεις, κίνητρα, προσωπικές αναστοχασμούς
- Προσθέστε περισσότερο context: background information, world-building details, character relationships, ιστορικό context, cultural elements
- Χρησιμοποίησε anime-style expansion techniques:
  * Flashbacks ή αναμνήσεις που εξηγούν συμπεριφορές
  * Εσωτερικοί μονολόγοι που αποκαλύπτουν σκέψεις χαρακτήρων
  * Λεπτομερείς αντιδράσεις: facial expressions, body language, physical sensations
  * Atmospheric descriptions: περιγραφές περιβάλλοντος που δημιουργούν immersion
  * Sensory details: τι βλέπουν, ακούν, μυρίζουν, αισθάνονται οι χαρακτήρες
- Προσθέστε περισσότερες αλληλεπιδράσεις: διαλόγους, character interactions, reactions μεταξύ χαρακτήρων
- Εμπλουτίσε το world-building: κανόνες του κόσμου, μαγικά συστήματα, τεχνολογία, κοινωνικές δομές
- Δώσε περισσότερη ατμόσφαιρα και immersion: περιγραφές που μεταφέρουν το συναίσθημα και το tone της σκηνής
- Κράτησε τη συνέπεια με το υπάρχον plot αλλά ΠΡΟΣΘΕΣΕ σημαντικό περιεχόμενο, όχι απλά padding
- Το επεκταμένο κείμενο πρέπει να είναι πιο πλούσιο, immersive και engaging από το αρχικό"""
            },
            'spellcheck': {
                'instruction': "Διόρθωσε την ορθογραφία και το συντακτικό αυτού του κειμένου",
                'details': """επικεντρώσου ΜΟΝΟ στην ορθογραφία, τους τόνους και τη σωστή γραμματική.
- ΜΗΝ αλλάξεις το νόημα ή το ύφος της ιστορίας.
- Διόρθωσε λάθη όπως: Missing accents (τόνοι), wrong vowels (ο/ω, ει/η/ι), συντακτικά λάθη.
- Σιγουρέψου ότι οι καταλήξεις των ρημάτων και των ονομάτων είναι σωστές.
- Το αποτέλεσμα πρέπει να είναι ΑΚΡΙΒΩΣ το ίδιο κείμενο αλλά ορθογραφικά σωστό."""
            },
        }

        # Get instruction based on type
        if is_summary:
            base_prompts_summary = {
                'continue': {
                    'instruction': "Συνέχισε αυτή την περίληψη (σύνοψη) anime ιστορίας",
                    'details': """προσθέτοντας στοιχεία για το τι θα ακολουθήσει, διατηρώντας το ύφος της σύνοψης (σαν κείμενο στο οπισθόφυλλο βιβλίου ή manga).
- ΜΗΝ γράφεις κανονική ιστορία ή διαλόγους. Γράψε περίληψη/σύνοψη. Πες μας για τι πράγμα μιλάει η ιστορία!
- Παρουσίασε τα κεντρικά ερωτήματα, τις προκλήσεις και τον απώτερο στόχο της ιστορίας."""
                },
                'improve': {
                    'instruction': "Βελτίωσε αυτή την περίληψη (σύνοψη) anime ιστορίας",
                    'details': """κάνοντάς την πιο ελκυστική, ενδιαφέρουσα και καλογραμμένη.
- ΜΗΝ γράφεις κανονική ιστορία ή διαλόγους. Γράψε περίληψη/σύνοψη (σαν κείμενο στο οπισθόφυλλο manga).
- Βελτίωσε τη ροή και το λεξιλόγιο. Ανάδειξε το κεντρικό 'hook' (το στοιχείο που τραβάει την προσοχή)."""
                },
                'expand': {
                    'instruction': "Δημιούργησε μια εκτενή περίληψη (σύνοψη) anime ιστορίας",
                    'details': """βασισμένη στην αρχική περίληψη. Η νέα περίληψη πρέπει να είναι 2-3 φορές μεγαλύτερη και να περιλαμβάνει λεπτομέρειες για να ιντριγκάρει τον αναγνώστη.
- Λεπτομέρειες των βασικών χαρακτήρων, των κινήτρων τους και του κόσμου.
- Το main conflict ή challenge που θα αντιμετωπίσουν οι χαρακτήρες.
- ΜΗΝ γράφεις κανονική ιστορία, παραγράφους δράσης ή διαλόγους. Το κείμενο να ΠΑΡΑΜΕΙΝΕΙ ΠΕΡΙΛΗΨΗ."""
                }
            }
            if suggestion_type in base_prompts_summary:
                instruction = base_prompts_summary[suggestion_type]['instruction']
                details = base_prompts_summary[suggestion_type]['details']
            else:
                instruction = "Βελτίωσε αυτή την περίληψη anime ιστορίας"
                details = "διατηρώντας το αυστηρό ύφος σύνοψης. Χωρίς διαλόγους."
        else:
            if suggestion_type in base_prompts:
                instruction = base_prompts[suggestion_type]['instruction']
                details = base_prompts[suggestion_type]['details']
            else:
                instruction = "Βελτίωσε αυτό το κομμάτι anime ιστορίας"
                details = "με anime-style γραφή και καλή ροή."

        prompt_parts = [
            f"Είσαι ένας έμπειρος συγγραφέας και editor anime ιστοριών με βαθιά κατανόηση του anime/manga storytelling. Η δουλειά σου είναι να {instruction.lower()}.",
            f"",
            f"=== ΚΕΙΜΕΝΟ ΠΡΟΣ ΕΠΕΞΕΡΓΑΣΙΑ ===",
            f"{text}",
            f"",
            f"=== ΟΔΗΓΙΕΣ ===",
            f"{details}",
            f""
        ]

        if not is_summary:
            prompt_parts.extend([
                f"=== ANIME-STYLE ΓΡΑΦΗ (για όλα τα genres) ===",
                f"- Χρησιμοποίησε ζωντανές, cinematic περιγραφές που δημιουργούν εικόνες",
                f"- Προσθέστε συναισθηματικές αντιδράσεις και εσωτερικούς μονολόγους όπου είναι σχετικό",
                f"- Χρησιμοποίησε anime tropes: dramatic pauses, emotional expressions, power-ups, character development moments",
                f"- Προσθέστε δυναμική αφήγηση με καλή ροή και pacing",
                f"- Χρησιμοποίησε show-don't-tell: περιγράψε πράξεις και συναισθήματα αντί να τα αναφέρεις απλά",
                f""
            ])

        prompt_parts.extend([
            f"=== GENRE-SPECIFIC ΟΔΗΓΙΕΣ ===",
            f"- Isekai: world-building, transportation elements, game-like systems, power progression",
            f"- Horror: atmospheric tension, psychological elements, suspense, fear-building",
            f"- Sci-Fi: technology integration, futuristic concepts, scientific accuracy (where needed), space elements",
            f"- Slice of Life: everyday realism, character moments, gentle pacing, relatable situations",
            f"- Supernatural: paranormal abilities, mystical elements, otherworldly powers, spirit interactions",
            f"- Thriller: fast pacing, plot twists, high stakes, tension-building, suspense",
            f"- Action: dynamic fight scenes, power systems, strategic combat, intensity",
            f"- Romance: emotional development, relationship building, romantic tension, character chemistry",
            f"- Fantasy: magic systems, mythical creatures, world-building, epic scope",
            f"- Mystery: clues, red herrings, investigation, plot reveals, logical progression",
            f"- Comedy: timing, situational humor, character quirks, comedic relief",
            f"- Drama: emotional depth, character conflicts, meaningful moments, character growth",
            f"",
            f"ΣΗΜΑΝΤΙΚΟ:",
            f"- Διατήρησε το ίδιο στυλ γραφής, tone και ατμόσφαιρα του αρχικού κειμένου",
            f"- Κράτησε απόλυτη συνέπεια με τους χαρακτήρες, το plot και το world-building",
            f"- Γράψε ΣΤΑ ΕΛΛΗΝΙΚΑ με φυσική ροή, σωστή γραμματική και rich vocabulary",
            f"- Μην προσθέτεις προλόγους, εξηγήσεις, σχόλια ή meta-text - ΜΟΝΟ το βελτιωμένο/συνέχιση κείμενο",
            f"- Το αποτέλεσμα πρέπει να είναι ready-to-use, seamless continuation/improvement του αρχικού κειμένου"
        ])

        # Add context if available
        if context:
            context_parts = []
            if context.get('title'):
                context_parts.append(f"Τίτλος Ιστορίας: {context['title']}")
            if context.get('characters'):
                context_parts.append(f"Βασικοί Χαρακτήρες: {', '.join(context['characters'])}")
                context_parts.append(f"  → Διατήρησε τη συμπεριφορά και τα χαρακτηριστικά τους συνεπή")
            if context.get('genres'):
                genres_list = context['genres']
                context_parts.append(f"Genres/Types: {', '.join(genres_list)}")
                
                # Genre-specific guidance
                genre_guidance = []
                if any('Isekai' in g or 'isekai' in g.lower() for g in genres_list):
                    genre_guidance.append("Isekai: world-building, transportation to another world, game-like elements, power systems")
                if any('Horror' in g or 'horror' in g.lower() for g in genres_list):
                    genre_guidance.append("Horror: atmospheric tension, psychological fear, supernatural elements, suspense")
                if any('Sci-Fi' in g or 'Sci-Fi' in g or 'science' in g.lower() for g in genres_list):
                    genre_guidance.append("Sci-Fi: technology, futuristic settings, scientific concepts, space elements")
                if any('Slice of Life' in g or 'slice' in g.lower() for g in genres_list):
                    genre_guidance.append("Slice of Life: everyday moments, character interactions, realistic situations, gentle pacing")
                if any('Supernatural' in g or 'supernatural' in g.lower() for g in genres_list):
                    genre_guidance.append("Supernatural: paranormal abilities, spirits, mystical elements, otherworldly powers")
                if any('Thriller' in g or 'thriller' in g.lower() for g in genres_list):
                    genre_guidance.append("Thriller: suspense, tension, plot twists, high stakes, fast pacing")
                
                if genre_guidance:
                    context_parts.append(f"  → Genre-specific elements: {'; '.join(genre_guidance)}")
                context_parts.append(f"  → Χρησιμοποίησε anime tropes και conventions που ταιριάζουν με αυτά τα genres")
            if context.get('universe'):
                context_parts.append(f"Σύμπαν: {context['universe']}")
                if context.get('universe_lore'):
                    context_parts.append(f"Lore: {context['universe_lore'][:200]}...")
                    context_parts.append(f"  → Σεβάσου τους κανόνες και το lore του σύμπαντος")
            if context_parts:
                prompt_parts.insert(-2, f"")
                prompt_parts.insert(-2, f"=== ΠΛΗΡΟΦΟΡΙΕΣ ΙΣΤΟΡΙΑΣ (για συνέπεια) ===")
                prompt_parts.insert(-2, "\n".join(context_parts))

        # Add user selections for better tailoring (from select_story_options)
        if selections:
            selection_parts = []
            if selections.get('story_types'):
                story_types_str = selections['story_types']
                selection_parts.append(f"Τύποι Ιστορίας: {story_types_str}")
                # Parse story types for genre-specific guidance
                story_types_list = [s.strip() for s in story_types_str.split(',') if s.strip()]
                if story_types_list:
                    genre_guidance = []
                    if any('Isekai' in g or 'isekai' in g.lower() for g in story_types_list):
                        genre_guidance.append("Isekai: world-building, transportation to another world, game-like systems, power progression")
                    if any('Action' in g or 'action' in g.lower() for g in story_types_list):
                        genre_guidance.append("Action: dynamic fight scenes, power systems, strategic combat, intensity")
                    if any('Adventure' in g or 'adventure' in g.lower() for g in story_types_list):
                        genre_guidance.append("Adventure: exploration, journey elements, discovery, epic quests")
                    if any('Horror' in g or 'horror' in g.lower() for g in story_types_list):
                        genre_guidance.append("Horror: atmospheric tension, psychological fear, suspense, fear-building")
                    if any('Sci-Fi' in g or 'Sci-Fi' in g or 'science' in g.lower() for g in story_types_list):
                        genre_guidance.append("Sci-Fi: technology integration, futuristic concepts, scientific accuracy, space elements")
                    if any('Slice of Life' in g or 'slice' in g.lower() for g in story_types_list):
                        genre_guidance.append("Slice of Life: everyday realism, character moments, gentle pacing, relatable situations")
                    if any('Supernatural' in g or 'supernatural' in g.lower() for g in story_types_list):
                        genre_guidance.append("Supernatural: paranormal abilities, mystical elements, otherworldly powers")
                    if any('Thriller' in g or 'thriller' in g.lower() for g in story_types_list):
                        genre_guidance.append("Thriller: fast pacing, plot twists, high stakes, tension-building")
                    if any('Romance' in g or 'romance' in g.lower() for g in story_types_list):
                        genre_guidance.append("Romance: emotional development, relationship building, romantic tension")
                    if any('Fantasy' in g or 'fantasy' in g.lower() for g in story_types_list):
                        genre_guidance.append("Fantasy: magic systems, mythical creatures, world-building, epic scope")
                    if any('Mystery' in g or 'mystery' in g.lower() for g in story_types_list):
                        genre_guidance.append("Mystery: clues, investigation, plot reveals, logical progression")
                    if any('Comedy' in g or 'comedy' in g.lower() for g in story_types_list):
                        genre_guidance.append("Comedy: timing, situational humor, character quirks, comedic relief")
                    if any('Drama' in g or 'drama' in g.lower() for g in story_types_list):
                        genre_guidance.append("Drama: emotional depth, character conflicts, meaningful moments, character growth")
                    if any('General' in g or 'general' in g.lower() for g in story_types_list):
                        genre_guidance.append("General: versatile anime-style storytelling adaptable to various themes")
                    if genre_guidance:
                        selection_parts.append(f"  → Genre-specific elements: {'; '.join(genre_guidance)}")
            
            if selections.get('characters'):
                characters_str = selections['characters']
                selection_parts.append(f"Βασικοί Χαρακτήρες (από επιλογές): {characters_str}")
                selection_parts.append(f"  → Χρησιμοποίησε αυτούς τους χαρακτήρες και διατήρησε τη συμπεριφορά τους συνεπή")
            
            if selections.get('tags'):
                selection_parts.append(f"Tags/Επιπλέον Genres: {selections['tags']}")
            
            if selections.get('universe'):
                selection_parts.append(f"Σύμπαν (από επιλογές): {selections['universe']}")
                if selections.get('universe_lore'):
                    selection_parts.append(f"Ιστορία/Κανόνες Σύμπαντος: {selections['universe_lore'][:200]}...")
                    selection_parts.append(f"  → Σεβάσου τους κανόνες και το lore του σύμπαντος")
            
            if selection_parts:
                if "=== ΠΛΗΡΟΦΟΡΙΕΣ ΙΣΤΟΡΙΑΣ ===" not in "\n".join(prompt_parts):
                    prompt_parts.insert(-2, f"")
                    prompt_parts.insert(-2, f"=== ΠΛΗΡΟΦΟΡΙΕΣ ΙΣΤΟΡΙΑΣ (από επιλογές χρήστη) ===")
                    prompt_parts.insert(-2, "\n".join(selection_parts))
                else:
                    # Merge with existing context section
                    idx = next(i for i, s in enumerate(prompt_parts) if "=== ΠΛΗΡΟΦΟΡΙΕΣ ΙΣΤΟΡΙΑΣ ===" in s)
                    prompt_parts.insert(idx + 1, "")
                    prompt_parts.insert(idx + 2, "--- Επιλογές Χρήστη ---")
                    prompt_parts.insert(idx + 3, "\n".join(selection_parts))

        # Find the position before "=== ΑΠΑΝΤΗΣΗ ===" for inserting context
        answer_idx = next((i for i, s in enumerate(prompt_parts) if "=== ΑΠΑΝΤΗΣΗ ===" in s), len(prompt_parts) - 2)
        
        # Add previous chapters context when writing new chapters (so AI continues the story)
        if previous_chapters and not is_summary and len(previous_chapters) > 0:
            chapters_section = [
                f"",
                f"=== ΠΡΟΗΓΟΥΜΕΝΑ ΚΕΦΑΛΑΙΑ (για συνέχεια ιστορίας) ===",
            ]
            
            for chapter in previous_chapters:
                chapter_content = chapter.get('content', '')
                chapter_title = chapter.get('title', f"Κεφάλαιο {chapter.get('number', '')}")
                # Limit chapter content to last 800 chars to avoid token limits
                if len(chapter_content) > 800:
                    chapter_content = "..." + chapter_content[-800:]
                chapters_section.append(f"")
                chapters_section.append(f"**{chapter_title}:**")
                chapters_section.append(f"{chapter_content}")
            
            chapters_section.extend([
                f"",
                f"ΣΗΜΑΝΤΙΚΟ: Το τρέχον κεφάλαιο πρέπει να ΣΥΝΕΧΙΖΕΙ την ιστορία από τα προηγούμενα κεφάλαια:",
                f"- Διατήρησε απόλυτη συνέπεια με τα γεγονότα, τους χαρακτήρες και τις εξελίξεις των προηγούμενων κεφαλαίων",
                f"- Χρησιμοποίησε τα προηγούμενα κεφάλαια ως βάση: τι έχει συμβεί, ποιοι είναι οι χαρακτήρες, τι έχουν μάθει, ποια είναι τα conflicts",
                f"- Συνέχισε το plot με φυσική ροή: το νέο κεφάλαιο πρέπει να προχωράει την ιστορία προς τα εμπρός",
                f"- Διατήρησε το ίδιο tone, στυλ γραφής και ατμόσφαιρα",
                f"- Αν υπάρχουν plot threads ή mysteries που άνοιξαν στα προηγούμενα, συνέχισέ τα ή αναπτύξτε τα",
                f"- Χρησιμοποίησε τους ίδιους χαρακτήρες με τις ίδιες προσωπικότητες, abilities και relationships",
                f"- Το κεφάλαιο πρέπει να αισθάνεται σαν φυσική συνέχεια, όχι σαν νέα αρχή",
                f""
            ])
            
            # Insert before "=== ΑΠΑΝΤΗΣΗ ==="
            for i, line in enumerate(chapters_section):
                prompt_parts.insert(answer_idx + i, line)
            answer_idx += len(chapters_section)  # Update index after insertion
        
        # Add summary context when writing chapters (so AI writes based on summary)
        if summary_context and not is_summary and len(summary_context.strip()) > 10:
            summary_section = [
                f"",
                f"=== ΠΕΡΙΛΗΨΗ ΙΣΤΟΡΙΑΣ (για συνέπεια) ===",
                f"{summary_context}",
                f"",
                f"ΣΗΜΑΝΤΙΚΟ: Το κεφάλαιο που θα γράψεις πρέπει να είναι ΑΠΟΛΥΤΑ ΣΥΝΕΠΕΙΣ με την παραπάνω περίληψη. Η περίληψη είναι η ΒΑΣΗ της ιστορίας. Χρησιμοποίησε την ως οδηγό για:",
                f"- Τους χαρακτήρες: χρησιμοποίησε τους χαρακτήρες που αναφέρονται, με τις προσωπικότητές και τα χαρακτηριστικά τους",
                f"- Το plot: το κεφάλαιο πρέπει να αναπτύσσει γεγονότα που αναφέρονται ή υπονοούνται στην περίληψη",
                f"- Το tone και genre: διατήρησε το ίδιο tone, genre και ατμόσφαιρα που περιγράφεται στην περίληψη",
                f"- Το world-building: χρησιμοποίησε τα στοιχεία του κόσμου που αναφέρονται (μαγεία, τεχνολογία, κανόνες, κτλ)",
                f"- Conflicts και challenges: αναπτύξε τα conflicts, challenges ή προβλήματα που αναφέρονται",
                f"- Κατεύθυνση: το κεφάλαιο πρέπει να προχωράει την ιστορία προς την κατεύθυνση που υπονοεί η περίληψη",
                f"",
                f"Η περίληψη είναι το roadmap - το κεφάλαιο πρέπει να την υλοποιεί, να την αναπτύσσει και να την φέρνει στη ζωή με anime-style γραφή."
            ]
            
            # Insert before "=== ΑΠΑΝΤΗΣΗ ===" (after previous chapters if they exist)
            for i, line in enumerate(summary_section):
                prompt_parts.insert(answer_idx + i, line)

        prompt_parts.append(f"")
        prompt_parts.append(f"=== ΑΠΑΝΤΗΣΗ ===")
        prompt_parts.append(f"Απάντησε ΜΟΝΟ με το βελτιωμένο/συνέχιση κείμενο, χωρίς επιπλέον σχόλια ή εξηγήσεις.")

        return "\n".join(prompt_parts)

    def get_branching_styles(self) -> Dict:
        """Επιστροφή διαθέσιμων στυλ διακλάδωσης για το UI"""
        return {k: {'name': v['name'], 'description': v['description']}
                for k, v in self.branching_styles.items()}

class AIResponseCache:
    """Απλή cache για απαντήσεις AI για μείωση κλήσεων API"""

    def __init__(self, max_size: int = 100):
        self.cache = {}
        self.max_size = max_size
        self.access_times = {}

    def get(self, key: str) -> Optional[str]:
        """Ανάκτηση αποθηκευμένης απάντησης αν υπάρχει και δεν έχει λήξει"""
        if key in self.cache:
            # Έλεγχος αν έχει λήξει
            if datetime.now() > self.cache[key]['expires_at']:
                del self.cache[key]
                if key in self.access_times:
                    del self.access_times[key]
                return None
            # Ενημέρωση χρόνου πρόσβασης
            self.access_times[key] = datetime.now()
            return self.cache[key]['response']
        return None

    def set(self, key: str, response: str, ttl_minutes: int = 30):
        """Αποθήκευση απάντησης με χρόνο ζωής"""
        # Καθαρισμός παλιών καταχωρήσεων αν η cache είναι γεμάτη
        if len(self.cache) >= self.max_size:
            self._clean_expired()

        self.cache[key] = {
            'response': response,
            'expires_at': datetime.now() + timedelta(minutes=ttl_minutes)
        }
        self.access_times[key] = datetime.now()

    def _clean_expired(self):
        """Αφαίρεση ληγμένων καταχωρήσεων"""
        now = datetime.now()
        expired_keys = [
            key for key, data in self.cache.items()
            if data['expires_at'] < now
        ]
        for key in expired_keys:
            del self.cache[key]
            if key in self.access_times:
                del self.access_times[key]

    def clear(self):
        """Εκκαθάριση όλων των αποθηκευμένων απαντήσεων"""
        self.cache.clear()
        self.access_times.clear()

# Global instances
prompt_manager = AIPromptManager()
response_cache = AIResponseCache()

def get_cache_key(story_id: int, style: Optional[str] = None, prompt_type: str = 'branching') -> str:
    """Δημιουργία κλειδιού cache για αιτήσεις AI"""
    key_parts = [str(story_id), prompt_type]
    if style:
        key_parts.append(style)
    return "_".join(key_parts)
