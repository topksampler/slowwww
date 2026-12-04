"""Diction: turn a beat as written (with code and math) into a line the voice model can say right.

The writer marks code with backticks and math with dollar signs:
    "Then `b = a;` and `b.push_back(3);`. So what is `a` now?"      ->  "Then bee equals ay. And bee dot push back three. So what is ay now?"
    "The state $S_t = S_{t-1} + v_t k_t^T$"                           ->  "The state ess sub tee equals ess sub tee minus one, plus vee sub tee, kay sub tee transpose"
Prose outside the marks goes to the LLM, which only marks which bare letters are variables ("a list called a").

  spoken(beat_text, context)  -> {'spoken': str, 'display': str, 'vars': {spoken_word: written}, 'how': 'rules'|'llm'}
  python3 diction.py "<text>"   # try one line
"""
import re, json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

LETTER = {'a': 'ay', 'b': 'bee', 'c': 'see', 'd': 'dee', 'e': 'ee', 'f': 'eff', 'g': 'jee', 'h': 'aitch', 'i': 'eye', 'j': 'jay', 'k': 'kay',
          'l': 'el', 'm': 'em', 'n': 'en', 'o': 'oh', 'p': 'pee', 'q': 'cue', 'r': 'ar', 's': 'ess', 't': 'tee', 'u': 'you', 'v': 'vee',
          'w': 'double you', 'x': 'ex', 'y': 'why', 'z': 'zee'}
GREEK = {'alpha', 'beta', 'gamma', 'delta', 'epsilon', 'zeta', 'eta', 'theta', 'iota', 'kappa', 'lambda', 'mu', 'nu', 'xi', 'pi', 'rho', 'sigma', 'tau', 'phi', 'chi', 'psi', 'omega'}
ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
TENS = 'twenty thirty forty fifty sixty seventy eighty ninety'.split()

def num(n):
    n = int(n)
    if n < 0: return 'minus ' + num(-n)
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10 - 2] + ('' if n % 10 == 0 else ' ' + ONES[n % 10])
    if n < 1000: return ONES[n // 100] + ' hundred' + ('' if n % 100 == 0 else ' ' + num(n % 100))
    for big, name in ((10 ** 9, 'billion'), (10 ** 6, 'million'), (1000, 'thousand')):
        if n >= big: return num(n // big) + ' ' + name + ('' if n % big == 0 else ' ' + num(n % big))

def number(tok):
    tok = tok.rstrip('uUlLfF') if not tok.lower().startswith('0x') else tok
    if tok.lower().startswith('0x'):  # hex: grouped in threes, letters by name ("f, four, zero" style)
        d = tok[2:].lower(); groups = [d[max(0, i - 3):i] for i in range(len(d), 0, -3)][::-1]
        say = lambda ch: num(int(ch)) if ch.isdigit() else LETTER[ch]
        return 'hex ' + ', '.join(' '.join(say(c) for c in g) for g in groups)
    if '.' in tok:
        a, b = tok.split('.', 1); return (num(a) if a else 'zero') + ' point ' + ' '.join(ONES[int(c)] for c in b)
    return num(tok)

def ident(name):
    """An identifier as spoken: single letters by name, snake and camel case split, digits as words."""
    if name in LETTER or name.lower() in LETTER and len(name) == 1: return LETTER[name.lower()]
    parts = []
    for p in re.split(r'_+', name):
        parts += re.findall(r'[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+', p)
    out = []
    for p in parts:
        if p.isdigit(): out.append(num(p))
        elif len(p) == 1: out.append(LETTER[p.lower()])
        else: out.append(WORDS.get(p, p))
    return ' '.join(out)

WORDS = {'ptr': 'pointer', 'std': '', 'cout': 'see out', 'cin': 'see in', 'endl': 'end line', 'printf': 'print f', 'nullptr': 'null pointer',
         'const': 'const', 'sizeof': 'size of', 'alignof': 'align of', 'offsetof': 'offset of', 'malloc': 'malloc', 'memcpy': 'mem copy',
         'str': 'string', 'vec': 'vec', 'idx': 'index', 'len': 'length', 'cuda': 'CUDA', 'int': 'int', 'uint': 'unsigned int', 'Malloc': 'malloc',
         'size_t': 'size tee', 'impl': 'impl', 'auto': 'auto', 'noexcept': 'no except', 'constexpr': 'const expr', 'decltype': 'decl type'}
TYPES = {'int', 'char', 'double', 'float', 'bool', 'void', 'long', 'short', 'unsigned', 'auto', 'size_t', 'string', 'int8_t', 'int32_t', 'int64_t', 'uint8_t', 'uint32_t', 'uint64_t'}
TEMPLATE = {'vector': 'vector of {}', 'unique_ptr': 'unique pointer to {}', 'shared_ptr': 'shared pointer to {}', 'weak_ptr': 'weak pointer to {}',
            'array': 'array of {}', 'optional': 'optional {}', 'make_unique': 'make unique {}', 'make_shared': 'make shared {}', 'move': 'move',
            'map': 'map from {}', 'unordered_map': 'unordered map from {}', 'pair': 'pair of {}', 'span': 'span of {}', 'atomic': 'atomic {}'}
OPS = {'==': 'equals equals', '!=': 'not equals', '<=': 'less than or equal to', '>=': 'greater than or equal to', '->': 'arrow', '::': '',
       '++': 'plus plus', '--': 'minus minus', '+=': 'plus equals', '-=': 'minus equals', '*=': 'times equals', '/=': 'divided by equals',
       '<<': ',', '>>': ',', '&&': 'and', '||': 'or', '=': 'equals', '+': 'plus', '-': 'minus', '/': 'divided by', '%': 'mod', '<': 'less than', '>': 'greater than',
       '!': 'not', '.': 'dot', ',': ',', ';': '.', '?': 'then', ':': 'else', '~': 'tilde', '^': 'x o r', '|': 'bit or'}
TOK = re.compile(r'\s*(//.*$|"(?:\\.|[^"])*"|\'(?:\\.|[^\'])\'|0[xX][0-9a-fA-F]+|\d+\.\d*|\d+[uUlL]*|[A-Za-z_]\w*|::|->|\+\+|--|[=!<>+\-*/]=|<<|>>|&&|\|\||\S)')

def _split(ts, sep):
    out, cur = [], []
    for x in ts:
        if x == sep: out.append(cur); cur = []
        else: cur.append(x)
    return out + [cur]

def code(src):
    """C++ snippet -> speech. Covers declarations, references, pointers, templates, calls, members, indexing, literals."""
    src = re.sub(r'^\s*#\s*include\s*[<"]([^>"]+)[>"]', r'include \1', src.strip())
    toks = [t for t in TOK.findall(src) if t and not t.startswith('//')]
    out, i, prev_type, decl = [], 0, False, False
    def peek(k=0): return toks[i + k] if i + k < len(toks) else ''
    while i < len(toks):
        t = toks[i]; nxt = peek(1)
        if t == 'std' and nxt == '::': i += 2; continue
        if t == 'include': out.append('include ' + ' '.join(toks[i + 1:])); break
        if re.match(r'[A-Za-z_]\w*$', t) and nxt == '<' and (t in TEMPLATE or t[0].isupper() or t in TYPES):  # template args up to the matching >
            depth, j = 0, i + 1
            while j < len(toks):
                depth += toks[j] == '<'; depth -= toks[j] == '>'
                if toks[j] == '>>': depth -= 2
                if depth <= 0: break
                j += 1
            inner = code(' '.join(toks[i + 2:j]).replace(' , ', ', ')).replace(' ,', ' and')
            if t in ('map', 'unordered_map'): inner = inner.replace(',', ' to', 1)
            out.append(TEMPLATE.get(t, ident(t) + ' of {}').format(inner))
            i = j + 1; prev_type = True; continue
        if t == 'sizeof' and nxt == '(':
            j = toks.index(')', i); out.append('the size of ' + code(' '.join(toks[i + 2:j]))); i = j + 1; prev_type = False; continue
        if t in ('&', '&&', '*'):
            if prev_type: out.append({'&': 'reference', '&&': 'double ampersand', '*': 'pointer'}[t]); i += 1; continue
            before = out[-1] if out else ''
            if t == '&' and (not out or before in ('equals', '(', ',', 'return', 'of')): out.append('address of'); i += 1; continue
            if t == '*' and (not out or before in ('equals', ',', 'return', '.', 'plus', 'minus')): out.append('star'); i += 1; continue
            out.append({'&': 'bit and', '&&': 'and', '*': 'times'}[t]); i += 1; continue
        if t == '(':
            if out and out[-1] in ('for', 'while', 'if'):  # for (a; b; c) -> for a, while b, then c
                j = toks.index(')', i) if ')' in toks[i:] else len(toks)
                parts = [code(' '.join(p)) for p in _split(toks[i + 1:j], ';')]
                out.append(', while '.join(parts[:2]) + (', then ' + parts[2] if len(parts) > 2 and parts[2] else '') + '.' if out[-1] == 'for' else ' '.join(parts) + ',')
                i = j + 1; continue
            if out and out[-1] not in OPS.values():  # a call: f(x, y) -> f of x and y ; f() -> f ; v.push_back(3) -> v dot push back three
                j, depth = i, 0
                while j < len(toks):
                    depth += toks[j] == '('; depth -= toks[j] == ')'
                    if depth == 0: break
                    j += 1
                args = code(' '.join(toks[i + 1:j]))
                method = len(out) > 1 and out[-2] in ('dot', 'arrow') or toks[i - 1] in ('move', 'forward', 'swap')
                if args and len(out) > 1 and out[-2] == 'new': out.append('holding ' + args); i = j + 1; prev_type = False; continue
                if args: out.append(('' if method else 'of ') + (args.replace(', ', ' and ', 1) if args.count(',') == 1 else args))
                i = j + 1; prev_type = False; continue
            i += 1; continue
        if t == ')': i += 1; continue
        if t == '[':
            j = toks.index(']', i); inner = code(' '.join(toks[i + 1:j]))
            if decl: out[-1] = 'array ' + out[-1].strip(' ,') + ', of ' + inner + ',' if inner else 'array ' + out[-1]
            else: out.append('at ' + inner)
            i = j + 1; continue
        if t == '{':
            j, depth = i, 0
            while j < len(toks):
                depth += toks[j] == '{'; depth -= toks[j] == '}'
                if depth == 0: break
                j += 1
            inner = code(' '.join(toks[i + 1:j]))
            if j == i + 1: out.append('open brace, close brace')
            elif ';' in toks[i + 1:j]: out.append('open brace. ' + inner + ' close brace')
            else:
                items = [x.strip() for x in inner.split(',') if x.strip()]
                out.append('holding ' + (', '.join(items[:-1]) + ' and ' + items[-1] if len(items) > 1 else (items[0] if items else 'nothing')))
            i = j + 1; continue
        if t.startswith('"'): out.append('the string ' + t[1:-1]); i += 1; continue
        if t.startswith("'"): out.append('the character ' + (LETTER.get(t[1].lower(), t[1]) if t[1].isalpha() else t[1])); i += 1; continue
        if re.match(r'0[xX]|\d', t): out.append(number(t)); i += 1; prev_type = False; continue
        if re.match(r'[A-Za-z_]\w*$', t):
            decl = prev_type and t not in TYPES
            prev_type = t in TYPES or t in ('const', 'struct', 'class') or (t[0].isupper() and peek(1) in ('&', '*', '&&'))
            w = WORDS.get(t)
            word = w if w is not None else (t if t in TYPES or t in ('return', 'for', 'while', 'if', 'else', 'new', 'delete', 'struct', 'class', 'template', 'typename', 'public', 'private') else ident(t))
            out.append(', ' + word + ',' if decl and peek(1) in ('=', ';', '', '{', '[', ',', ')') else word)  # the declared name gets commas: "int reference, ar, equals ex"
            i += 1; continue
        decl = False
        w = OPS.get(t, '')
        if t == '>' and False: pass
        out.append(w); prev_type = False; i += 1
    s = ' '.join(x for x in out if x)
    s = re.sub(r'\s+([,.])', r'\1', s); s = re.sub(r'\s{2,}', ' ', s); s = re.sub(r',\s*\.', '.', s); s = re.sub(r'\.\s*,', '.', s); s = re.sub(r'([,.])(\s*\1)+', r'\1', s)
    return s.strip(' ,')

def math(src):
    """TeX-ish math -> speech."""
    s = src
    s = re.sub(r'\\sqrt\{([^{}]+)\}', r' the square root of \1 ', s)
    s = re.sub(r'\\frac\{([^{}]+)\}\{([^{}]+)\}', r' (\1) over (\2) ', s)
    s = re.sub(r'\\mathbb\{R\}', ' R ', s); s = re.sub(r'\\(?:mathbf|mathrm|text|boldsymbol)\{([^{}]+)\}', r'\1', s)
    s = re.sub(r'\^\{?(?:T|\\top)\}?', ' transpose ', s); s = re.sub(r'\^\{?-1\}?', ' inverse ', s)
    s = re.sub(r'\^\{?2\}?', ' squared ', s); s = re.sub(r'\^\{?3\}?', ' cubed ', s)
    s = re.sub(r'\^\{([^{}]+)\}|\^(\w)', lambda m: ' to the ' + (m.group(1) or m.group(2)) + ' ', s)
    s = re.sub(r'_\{([^{}]+)\}|_(\w)', lambda m: ' sub ' + (m.group(1) or m.group(2)) + ' ', s)
    rep = {r'\sum': ' the sum of ', r'\prod': ' the product of ', r'\cdot': ' times ', r'\times': ' times ', r'\odot': ' element wise times ', r'\in': ' in ',
           r'\leftarrow': ' gets ', r'\to': ' to ', r'\approx': ' is about ', r'\le': ' at most ', r'\ge': ' at least ', r'\neq': ' is not ', r'\sqrt': ' the square root of ',
           r'\exp': ' e to the ', r'\log': ' log ', r'\|': ' norm ', r'\left': '', r'\right': '', '(': ' ', ')': ' ', '{': ' ', '}': ' ', '[': ' ', ']': ' '}
    for k in sorted(rep, key=len, reverse=True): s = s.replace(k, rep[k])  # longest first: \left before \le
    s = re.sub(r'\\(' + '|'.join(GREEK) + r')\b', r' \1 ', s, flags=re.I)
    toks = re.findall(r'\d+\.\d+|\d+|[A-Za-z]+|[=+\-*/<>,]', s); out = []
    for t in toks:
        if t.isdigit() or re.match(r'\d+\.\d+', t): out.append(number(t))
        elif len(t) == 1 and t.isalpha(): out.append(LETTER[t.lower()])
        elif t in '=+-*/<>,': out.append({'=': 'equals', '+': 'plus', '-': 'minus', '*': 'times', '/': 'over', '<': 'less than', '>': 'greater than', ',': ','}[t])
        else: out.append(t)
    return re.sub(r'\s+,', ',', ' '.join(out)).strip()

def rules(text):
    """Code and math spans by rule; returns (text with spans spoken, list of letter variables seen in code)."""
    seen = set()
    def c(m):
        for v in re.findall(r'(?<![\w.])([A-Za-z])(?![\w(])', m.group(1)): seen.add(v)
        return code(m.group(1))
    def mm(m): return math(m.group(1))
    t = re.sub(r'`([^`]+)`', c, text)
    t = re.sub(r'\$\$?([^$]+)\$\$?', mm, t)
    return t, seen

SYSTEM = """You prepare narration for a text to speech voice in a teaching video about code and math.
You get one line of narration (code already turned into words) plus context: the code on screen and the variable names in play.
Your only jobs:
1. Find every bare letter or short name in the prose that is a VARIABLE or a math symbol, not an English word. Wrap each one in double square brackets: [[a]], [[B]], [[x]].
   Example: "a list called a, then b equals a" -> "a list called [[a]], then [[b]] equals [[a]]". The article "a" and the pronoun "I" are words, never wrap them.
2. Make the line safe for the voice model, changing as few words as possible: break a very long comma list into short sentences; spell out any symbol left over (&, *, <, >, ::, _, ^, #, {, }) in words. Do not add filler words.
Never change the meaning, the order of ideas, numbers, or the teacher's wording beyond that. Keep [pause N] markers exactly.
Reply as JSON: {"spoken": "..."}"""

def spoken(text, context='', use_llm=True):
    display = re.sub(r'[`$]', '', text)
    t, seen = rules(text)
    letters_left = re.findall(r'(?<![\w\[])([A-Za-z])(?![\w\]])', re.sub(r'\[pause [0-9.]+\]', '', t))
    needs = use_llm and (any(l not in ('a', 'A', 'I') for l in letters_left) or any(l in ('a', 'A') for l in letters_left) and (seen & {'a', 'A'} or 'called a' in t or re.search(r'\ba\b[ ,.?]*(equals|now|is|has|holds)', t))
                         or re.search(r'[&*<>_^#{}]|::', t))
    how = 'rules'
    if needs:
        import llm
        try:
            r = llm.chat('diction', SYSTEM, json.dumps({'line': t, 'context': context[:1500], 'variables_in_code': sorted(seen)}))
            cand = r.get('spoken', '')
            a, b = set(re.findall(r'[a-z]+', t.lower())), set(re.findall(r'[a-z]+', re.sub(r'\[\[|\]\]', '', cand).lower()))
            if cand and len(a & b) / max(1, len(a)) > 0.8: t, how = cand, 'llm'
        except Exception as e: print('diction llm failed:', e, file=sys.stderr)
    vars_ = {}
    def wrap(m):
        w = m.group(1); s = ident(w) if len(w) > 1 else LETTER[w.lower()]; vars_[s] = w; return s
    t = re.sub(r'\[\[([A-Za-z_]\w*)\]\]', wrap, t)
    t = re.sub(r'\.\s*\.(?!\.)', '.', re.sub(r'\s{2,}', ' ', t)).strip(); t = t[:1].upper() + t[1:]
    return {'spoken': t, 'display': display, 'vars': vars_, 'how': how}

if __name__ == '__main__':
    for line in sys.argv[1:] or [l for l in sys.stdin.read().split('\n') if l.strip()]:
        print(json.dumps(spoken(line), indent=1))

# ---------- verify: did the voice say the spoken line? ----------
BACK = {v: k for k, v in LETTER.items()}
def _toks(s):
    s = re.sub(r'\[pause [0-9.]+\]', ' ', s.lower()); out = []
    for w in re.findall(r"[a-z]+|\d+", s):
        if w.isdigit(): out += num(w).split()
        else: out.append(BACK.get(w, w))  # "ay" and "a" both count as the letter a
    return out

def similarity(spoken_line, heard):
    import difflib
    a, b = _toks(spoken_line), _toks(heard)
    return round(difflib.SequenceMatcher(None, a, b).ratio(), 3)
