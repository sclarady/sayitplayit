"""Everything the games teach. key -> (text shown, picture)."""
GAMES = {
 'letters': [(c, c.upper()) for c in 'abcdefghijklmnopqrstuvwxyz'],
 'numbers': [(str(n), str(n)) for n in range(1, 11)],
 'colors': [(c, c) for c in 'red blue green yellow orange purple pink brown black white'.split()],
 'cv': [(w, w) for w in 'no go two hi bye shoe moo boo bee key tea pie toe see'.split()],
 'vc': [(w, w) for w in 'up on in out off eat ice egg ouch owl ape eight'.split()],
 'cvc': [(w, w) for w in 'cat dog cup hat bus bed pig sun bug duck sock fish moon ball boat hug web hot'.split()],
 'cvcv': [(w, {'tv': 'TV'}.get(w, w)) for w in 'mama dada mommy daddy bye-bye no-no choo-choo boo-boo yo-yo baby puppy bunny cookie cocoa taco teddy tv'.split()],
}
# How each two-beat word is split for the two train cars.
BEATS = {'mama': ('ma', 'ma'), 'dada': ('da', 'da'), 'mommy': ('mom', 'my'), 'daddy': ('dad', 'dy'),
 'bye-bye': ('bye', 'bye'), 'no-no': ('no', 'no'), 'choo-choo': ('choo', 'choo'), 'boo-boo': ('boo', 'boo'),
 'yo-yo': ('yo', 'yo'), 'baby': ('ba', 'by'), 'puppy': ('pup', 'py'), 'bunny': ('bun', 'ny'),
 'cookie': ('coo', 'kie'), 'cocoa': ('co', 'coa'), 'taco': ('ta', 'co'), 'teddy': ('ted', 'dy'), 'tv': ('T', 'V')}
COLOR = {'red': '#E23B35', 'blue': '#2F7DE1', 'green': '#2FA85A', 'yellow': '#FFD23F', 'orange': '#FF8A2B',
 'purple': '#8A4FD0', 'pink': '#FF7FB6', 'brown': '#8C5A35', 'black': '#2B2B30', 'white': '#FFFFFF'}
PRAISE = ['yes', 'i_heard_you', 'you_did_it', 'wow']
# Things the game says that are not words to practise.
PHRASES = [('yes', 'Yes!'), ('i_heard_you', 'I heard you!'), ('you_did_it', 'You did it!'), ('wow', 'Wow!')]
NUMBER_WORDS = 'one two three four five six seven eight nine ten'.split()


def spoken(game, key, text):
    """What the voice actually says for an item."""
    if game == 'numbers': return NUMBER_WORDS[int(key) - 1]
    if game == 'letters': return 'the letter ' + key.upper()
    return text
