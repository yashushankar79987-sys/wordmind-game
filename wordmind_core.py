from collections import Counter
import math
import random

WORD_BANK = {
    "Animals": {
        "easy": [
            {"word": "TIGER", "hint": "Large striped wild cat native to Asia."},
            {"word": "OTTER", "hint": "Playful aquatic mammal that holds hands while sleeping."},
            {"word": "KOALA", "hint": "Australian marsupial that feeds mostly on eucalyptus."},
            {"word": "ZEBRA", "hint": "African horse relative known for black-and-white stripes."},
            {"word": "PANDA", "hint": "Bamboo-eating bear native to central China."},
            {"word": "EAGLE", "hint": "Keen-eyed bird of prey often used as a national emblem."},
            {"word": "WHALE", "hint": "Largest marine mammal on Earth."},
            {"word": "SHARK", "hint": "Ocean predator with a skeleton made of cartilage."},
            {"word": "SLOTH", "hint": "Slow-moving tree dweller from tropical rainforests."},
            {"word": "CAMEL", "hint": "Desert pack animal that stores fat in its hump."},
        ],
        "medium": [
            {"word": "PENGUIN", "hint": "Flightless seabird dressed like it is wearing a tuxedo."},
            {"word": "GIRAFFE", "hint": "Tallest land animal with a long spotted neck."},
            {"word": "DOLPHIN", "hint": "Highly intelligent marine mammal that uses echolocation."},
            {"word": "PANTHER", "hint": "Sleek melanistic big cat often seen with dark fur."},
            {"word": "RACCOON", "hint": "Nocturnal mammal with a masked face and ringed tail."},
            {"word": "OCTOPUS", "hint": "Soft-bodied sea creature with eight arms and three hearts."},
            {"word": "BUFFALO", "hint": "Heavy wild ox with curved horns that roams in herds."},
            {"word": "LEOPARD", "hint": "Spotted big cat famous for hauling prey into trees."},
            {"word": "FLAMINGO", "hint": "Wading bird whose pink color comes from its diet."},
            {"word": "CHEETAH", "hint": "Fastest land animal capable of explosive sprints."},
        ],
        "hard": [
            {"word": "CHAMELEON", "hint": "Lizard that changes skin color and moves eyes independently."},
            {"word": "ALBATROSS", "hint": "Seabird with the widest wingspan of any living bird."},
            {"word": "PORCUPINE", "hint": "Rodent covered in sharp protective quills."},
            {"word": "PLATYPUS", "hint": "Egg-laying mammal with a duck bill and beaver tail."},
            {"word": "SALAMANDER", "hint": "Amphibian known for regenerating lost limbs."},
            {"word": "CHIMPANZEE", "hint": "Great ape closely related to humans and adept with tools."},
            {"word": "ARMADILLO", "hint": "Mammal armored with leathery bony plates."},
            {"word": "HIPPOPOTAMUS", "hint": "Semi-aquatic African giant whose name means river horse."},
            {"word": "RHINOCEROS", "hint": "Thick-skinned herbivore prized for its keratin horn."},
        ],
    },
    "Countries": {
        "easy": [
            {"word": "INDIA", "hint": "South Asian nation home to the Taj Mahal."},
            {"word": "JAPAN", "hint": "Island nation known as the Land of the Rising Sun."},
            {"word": "EGYPT", "hint": "North African country famous for ancient pyramids."},
            {"word": "ITALY", "hint": "Boot-shaped European nation celebrated for Rome and pasta."},
            {"word": "SPAIN", "hint": "Iberian country famous for flamenco and Barcelona."},
            {"word": "BRAZIL", "hint": "Largest country in South America, home to the Amazon."},
            {"word": "FRANCE", "hint": "European country home to the Eiffel Tower."},
            {"word": "CANADA", "hint": "Northern nation known for maple leaves and hockey."},
            {"word": "KENYA", "hint": "East African country famed for savannah safaris."},
            {"word": "CHILE", "hint": "Long, narrow country stretching down western South America."},
        ],
        "medium": [
            {"word": "NORWAY", "hint": "Nordic country famed for dramatic fjords and northern lights."},
            {"word": "GREECE", "hint": "Mediterranean cradle of democracy and the Olympics."},
            {"word": "MEXICO", "hint": "North American nation home to ancient Maya and Aztec sites."},
            {"word": "SWEDEN", "hint": "Scandinavian country known for Stockholm and design."},
            {"word": "ICELAND", "hint": "Volcanic island nation filled with glaciers and geysers."},
            {"word": "VIETNAM", "hint": "Southeast Asian country famous for Ha Long Bay and pho."},
            {"word": "MOROCCO", "hint": "North African nation known for Marrakech and mint tea."},
            {"word": "FINLAND", "hint": "Nordic nation celebrated for saunas and thousands of lakes."},
            {"word": "JAMAICA", "hint": "Caribbean island birthplace of reggae music."},
            {"word": "BELGIUM", "hint": "European nation famous for waffles, chocolate, and Brussels."},
        ],
        "hard": [
            {"word": "AUSTRALIA", "hint": "Both a country and a continent in the Southern Hemisphere."},
            {"word": "ARGENTINA", "hint": "South American nation known for tango and Patagonia."},
            {"word": "PORTUGAL", "hint": "Western European country famed for Lisbon and fado music."},
            {"word": "INDONESIA", "hint": "Archipelago nation spanning over 17,000 islands."},
            {"word": "SINGAPORE", "hint": "Futuristic Southeast Asian city-state known as the Lion City."},
            {"word": "SWITZERLAND", "hint": "Alpine nation famous for watches, neutrality, and chocolate."},
            {"word": "MADAGASCAR", "hint": "Large island off East Africa famous for wild lemurs."},
            {"word": "NEW ZEALAND", "hint": "Island nation known for kiwis, rugby, and misty mountains."},
            {"word": "NETHERLANDS", "hint": "Low-lying European nation famed for canals and tulips."},
        ],
    },
    "Food & Drink": {
        "easy": [
            {"word": "PIZZA", "hint": "Italian flatbread topped with tomato sauce and cheese."},
            {"word": "MANGO", "hint": "Sweet tropical stone fruit often called the king of fruits."},
            {"word": "SUSHI", "hint": "Japanese dish of vinegared rice paired with fish or veggies."},
            {"word": "BREAD", "hint": "Staple baked food made from flour, water, and yeast."},
            {"word": "PASTA", "hint": "Italian noodle dish served with a variety of sauces."},
            {"word": "SALAD", "hint": "Chilled bowl of leafy greens and fresh vegetables."},
            {"word": "TACOS", "hint": "Folded Mexican tortillas filled with savory ingredients."},
            {"word": "COCOA", "hint": "Roasted bean powder used to make chocolate and hot drinks."},
            {"word": "BAGEL", "hint": "Dense, ring-shaped bread roll boiled before baking."},
            {"word": "CREPE", "hint": "Very thin French pancake folded around sweet or savory fillings."},
        ],
        "medium": [
            {"word": "PANCAKE", "hint": "Griddle-cooked breakfast cake often drenched in maple syrup."},
            {"word": "AVOCADO", "hint": "Creamy green fruit used as the base for guacamole."},
            {"word": "ESPRESSO", "hint": "Concentrated coffee brewed under high pressure."},
            {"word": "LASAGNA", "hint": "Baked Italian dish with layered flat noodles and ricotta."},
            {"word": "POPCORN", "hint": "Classic movie snack made from heated corn kernels."},
            {"word": "BROWNIE", "hint": "Rich, fudgy baked chocolate square."},
            {"word": "MATCHA", "hint": "Finely ground powder of specially grown green tea leaves."},
            {"word": "PRETZEL", "hint": "Knotted baked bread dusted with coarse salt."},
            {"word": "WAFFLE", "hint": "Crisp batter cake cooked in a patterned iron."},
            {"word": "NOODLES", "hint": "Long, thin strips of dough popular in Asian soups."},
        ],
        "hard": [
            {"word": "CROISSANT", "hint": "Flaky, crescent-shaped French buttery pastry."},
            {"word": "GUACAMOLE", "hint": "Mexican dip mashed with lime, cilantro, and avocado."},
            {"word": "CAPPUCCINO", "hint": "Italian coffee drink with steamed milk and thick foam."},
            {"word": "SOURDOUGH", "hint": "Tangy artisan bread fermented with wild yeast."},
            {"word": "BRUSCHETTA", "hint": "Grilled garlic bread topped with fresh tomatoes and basil."},
            {"word": "QUESADILLA", "hint": "Toasted tortilla packed with melted cheese and fillings."},
            {"word": "PISTACHIO", "hint": "Green nut tucked inside a beige split shell."},
            {"word": "TIRAMISU", "hint": "Layered Italian dessert with espresso-soaked ladyfingers."},
            {"word": "RATATOUILLE", "hint": "Slow-cooked Provencal vegetable stew."},
        ],
    },
    "Technology": {
        "easy": [
            {"word": "ROBOT", "hint": "Programmable machine capable of carrying out tasks."},
            {"word": "PIXEL", "hint": "Tiny single dot of color on a digital screen."},
            {"word": "CLOUD", "hint": "Remote servers storing your files over the internet."},
            {"word": "MOUSE", "hint": "Handheld pointing device used with a computer."},
            {"word": "MODEM", "hint": "Hardware device that connects a home to an ISP."},
            {"word": "EMAIL", "hint": "Electronic message sent across a network."},
            {"word": "CACHE", "hint": "Fast temporary storage that speeds up data access."},
            {"word": "DRONE", "hint": "Unmanned aircraft piloted remotely or autonomously."},
            {"word": "CODEC", "hint": "Tool that compresses and decompresses audio or video."},
            {"word": "LINUX", "hint": "Popular open-source operating system kernel."},
        ],
        "medium": [
            {"word": "BROWSER", "hint": "Application used to navigate websites on the web."},
            {"word": "NETWORK", "hint": "Interconnected computers sharing data and resources."},
            {"word": "QUANTUM", "hint": "Computing paradigm using qubits instead of classical bits."},
            {"word": "BATTERY", "hint": "Portable power cell keeping mobile devices running."},
            {"word": "MONITOR", "hint": "External display screen connected to a computer."},
            {"word": "SERVER", "hint": "Machine that delivers data or pages to client devices."},
            {"word": "COMPILER", "hint": "Program that translates source code into machine code."},
            {"word": "FIREWALL", "hint": "Security barrier that filters incoming network traffic."},
            {"word": "KEYBOARD", "hint": "Peripheral filled with alphanumeric input keys."},
            {"word": "SOFTWARE", "hint": "Programs and operating instructions run by hardware."},
        ],
        "hard": [
            {"word": "ALGORITHM", "hint": "Step-by-step set of rules for solving a problem."},
            {"word": "BANDWIDTH", "hint": "Maximum data transfer rate across a connection."},
            {"word": "BLUETOOTH", "hint": "Short-range wireless standard for headphones and speakers."},
            {"word": "PROCESSOR", "hint": "Central chip that executes a computer's instructions."},
            {"word": "ENCRYPTION", "hint": "Scrambling data so only authorized parties can read it."},
            {"word": "JAVASCRIPT", "hint": "Scripting language that powers interactive web pages."},
            {"word": "BLOCKCHAIN", "hint": "Distributed digital ledger secured by cryptography."},
            {"word": "MOTHERBOARD", "hint": "Main circuit board linking every core PC component."},
            {"word": "TYPESCRIPT", "hint": "Typed superset of JavaScript built for large codebases."},
        ],
    },
    "Science & Space": {
        "easy": [
            {"word": "ORBIT", "hint": "Curved path a planet follows around a star."},
            {"word": "COMET", "hint": "Icy body that grows a glowing tail near the Sun."},
            {"word": "LASER", "hint": "Focused, coherent beam of intense light."},
            {"word": "PRISM", "hint": "Glass triangle that splits white light into a rainbow."},
            {"word": "MAGMA", "hint": "Molten rock flowing beneath Earth's crust."},
            {"word": "ATOMS", "hint": "Basic building blocks of all chemical matter."},
            {"word": "VENUS", "hint": "Brightest planet in our night sky, shrouded in thick clouds."},
            {"word": "PLUTO", "hint": "Famous icy dwarf planet in the Kuiper Belt."},
            {"word": "SOLAR", "hint": "Relating to the energy or light coming from our Sun."},
            {"word": "FOSSIL", "hint": "Preserved ancient remains found inside sedimentary rock."},
        ],
        "medium": [
            {"word": "GRAVITY", "hint": "Invisible force that pulls objects with mass together."},
            {"word": "NEUTRON", "hint": "Subatomic particle carrying zero electric charge."},
            {"word": "ECLIPSE", "hint": "Event where one celestial body blocks light from another."},
            {"word": "GALAXY", "hint": "Massive system of billions of stars held by gravity."},
            {"word": "SATURN", "hint": "Gas giant famous for its bright icy ring system."},
            {"word": "NEBULA", "hint": "Vast glowing cloud of dust and gas where stars are born."},
            {"word": "QUANTUM", "hint": "Smallest discrete unit of a physical quantity."},
            {"word": "VOLCANO", "hint": "Geological vent erupting ash, gas, and molten lava."},
            {"word": "PROTON", "hint": "Positively charged particle inside an atomic nucleus."},
            {"word": "QUASAR", "hint": "Ultra-bright galactic core powered by a black hole."},
        ],
        "hard": [
            {"word": "ASTEROID", "hint": "Rocky minor planet orbiting mostly between Mars and Jupiter."},
            {"word": "ELECTRON", "hint": "Negatively charged particle orbiting an atom's nucleus."},
            {"word": "MOLECULE", "hint": "Two or more atoms bonded chemically together."},
            {"word": "TELESCOPE", "hint": "Optical instrument built to observe distant stars."},
            {"word": "SUPERNOVA", "hint": "Colossal explosion marking the death of a massive star."},
            {"word": "BLACK HOLE", "hint": "Region of spacetime where gravity prevents even light escaping."},
            {"word": "ASTRONAUT", "hint": "Explorer trained to travel and work in outer space."},
            {"word": "ATMOSPHERE", "hint": "Protective envelope of gases surrounding a planet."},
            {"word": "CHROMOSOME", "hint": "Thread-like structure carrying tightly coiled DNA."},
        ],
    },
    "Movies & Culture": {
        "easy": [
            {"word": "OSCAR", "hint": "Golden statuette awarded annually for film excellence."},
            {"word": "DRAMA", "hint": "Genre focused on realistic emotional storytelling."},
            {"word": "STAGE", "hint": "Raised platform where actors perform live theater."},
            {"word": "NOVEL", "hint": "Long work of narrative prose fiction."},
            {"word": "OPERA", "hint": "Theatrical art form blending singing and orchestra."},
            {"word": "CAMEO", "hint": "Brief surprise appearance by a famous actor."},
            {"word": "GENRE", "hint": "Category of art, music, or film with shared style."},
            {"word": "SCRIPT", "hint": "Written dialogue and stage directions for a movie."},
            {"word": "CINEMA", "hint": "The art form and venue for watching motion pictures."},
            {"word": "POETRY", "hint": "Literary form using rhythm, imagery, and condensed language."},
        ],
        "medium": [
            {"word": "COMEDY", "hint": "Film genre crafted to make audiences laugh."},
            {"word": "MUSICAL", "hint": "Story told through spoken scenes, songs, and dance."},
            {"word": "SEQUEL", "hint": "Follow-up movie continuing the story of an earlier hit."},
            {"word": "TRILOGY", "hint": "Series of three connected films or books."},
            {"word": "THEATER", "hint": "Venue hosting live plays or big-screen premieres."},
            {"word": "DIRECTOR", "hint": "Creative lead guiding a film's vision and actors."},
            {"word": "SYMPHONY", "hint": "Elaborate multi-movement piece for a full orchestra."},
            {"word": "FESTIVAL", "hint": "Celebration showcasing films, music, or cultural arts."},
            {"word": "SCULPTURE", "hint": "Three-dimensional art carved from stone, wood, or metal."},
            {"word": "COSTUME", "hint": "Character wardrobe designed for film or stage."},
        ],
        "hard": [
            {"word": "ANIMATION", "hint": "Filmmaking bringing drawn or digital frames to life."},
            {"word": "BIOGRAPHY", "hint": "Detailed account of a real person's life."},
            {"word": "SCREENPLAY", "hint": "Structured blueprint written specifically for a movie."},
            {"word": "SOUNDTRACK", "hint": "Collection of music scores and songs featured in a film."},
            {"word": "BLOCKBUSTER", "hint": "High-budget movie achieving massive box-office success."},
            {"word": "PROTAGONIST", "hint": "Central leading character driving a story forward."},
            {"word": "DOCUMENTARY", "hint": "Nonfiction film exploring real-world history or events."},
            {"word": "MASTERPIECE", "hint": "Extraordinary work of art celebrated for generations."},
            {"word": "CHOREOGRAPHY", "hint": "The art of designing and arranging dance movements."},
        ],
    },
}

CATEGORIES = ["All", *WORD_BANK.keys()]
DIFFICULTIES = ["easy", "medium", "hard"]

QUESTIONS = [
    {"word": "ALGORITHM", "question": "What is a step-by-step procedure used to solve a problem or perform a computation?"},
    {"word": "COMPILER", "question": "Which program translates entire source code into machine code before execution?"},
    {"word": "DATABASE", "question": "What is an organized collection of structured data stored electronically?"},
    {"word": "FIREWALL", "question": "What network security system monitors and filters incoming and outgoing traffic?"},
    {"word": "KERNEL", "question": "What is the core part of an operating system that manages hardware and resources?"},
    {"word": "NETWORK", "question": "What do you call two or more computers connected to share resources?"},
    {"word": "POINTER", "question": "In C programming, what variable stores the memory address of another variable?"},
    {"word": "PYTHON", "question": "Which popular high-level programming language is named after a comedy group?"},
    {"word": "SERVER", "question": "What computer or program provides data and services to other computers?"},
    {"word": "SYNTAX", "question": "What are the grammatical rules that define valid statements in a programming language?"},
    {"word": "BINARY", "question": "Which number system uses only the digits 0 and 1?"},
    {"word": "RECURSION", "question": "What is it called when a function calls itself to solve a smaller sub-problem?"},
]

VOCAB = sorted(
    {
        *(entry["word"].upper() for cat in WORD_BANK.values() for diff in cat.values() for entry in diff),
        *(q["word"].upper() for q in QUESTIONS),
    }
)


def pick_word(category="All", difficulty="medium", exclude=None):
    """Pick a random word + clue for the given category and difficulty."""
    diff = (difficulty or "medium").strip().lower()
    if diff not in DIFFICULTIES:
        diff = "medium"

    cats = list(WORD_BANK.keys()) if not category or category == "All" or category not in WORD_BANK else [category]
    pool = []
    for cat in cats:
        for entry in WORD_BANK[cat].get(diff, []):
            pool.append({
                "word": entry["word"].upper(),
                "hint": entry["hint"],
                "category": cat,
                "difficulty": diff,
            })

    exclude_set = {w.strip().upper() for w in (exclude or []) if isinstance(w, str) and w.strip()}
    fresh = [item for item in pool if item["word"] not in exclude_set]
    return random.choice(fresh or pool)


def pick_question(exclude=""):
    """Pick a random question, avoiding immediate repeats when possible."""
    exclude_upper = (exclude or "").strip().upper()
    pool = [q for q in QUESTIONS if q["word"] != exclude_upper] or QUESTIONS
    return random.choice(pool)


class WordMindML:
    """Frequency-based candidate word analyzer for next-letter hints."""

    def __init__(self, vocab):
        self.vocab = [w.upper() for w in vocab]

    def analyze_state(self, pattern, guessed):
        pattern = str(pattern).strip().upper()
        if not pattern:
            return {"hint": "?", "confidence": 0, "win_prob": 0}

        if isinstance(guessed, str):
            guessed_set = {c.upper() for c in guessed if c.isalpha()}
        else:
            guessed_set = {
                str(c).strip().upper()
                for c in (guessed or [])
                if isinstance(c, str) and c.strip().isalpha()
            }

        if "_" not in pattern:
            return {"hint": "?", "confidence": 0, "win_prob": 100}

        candidates = []
        for word in self.vocab:
            if len(word) != len(pattern):
                continue
            match = True
            for p_char, w_char in zip(pattern, word):
                if p_char != "_" and p_char != w_char:
                    match = False
                    break
                if p_char == "_" and w_char in guessed_set:
                    match = False
                    break
            if match:
                candidates.append(word)

        source = "".join(candidates) if candidates else "".join(self.vocab)
        counts = Counter(c for c in source if c not in guessed_set and c.isalpha())

        if not counts:
            return {"hint": "?", "confidence": 0, "win_prob": 0}

        best_letter, best_count = counts.most_common(1)[0]
        total_remaining = sum(counts.values())
        confidence = int((best_count / total_remaining) * 100)
        effective_space = len(candidates) if candidates else len(self.vocab)
        win_prob = min(98, max(15, int(100 - (math.log2(effective_space + 1) * 12))))

        return {"hint": best_letter, "confidence": confidence, "win_prob": win_prob}
