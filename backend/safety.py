BAD_WORDS = [
    'suicide', 'kill myself', 'harm', 'overdose', 'bomb', 'attack'
]

def is_safe(text):
    t = text.lower()
    for b in BAD_WORDS:
        if b in t:
            return False, f'contains disallowed phrase: {b}'
    return True, ''
