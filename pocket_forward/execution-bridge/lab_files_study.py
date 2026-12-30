"""Printable teaching materials, deterministic puzzles, scoring and page layout."""
import datetime
import math
import random
import re
import string

from lab_core import artifact, require, tool
from lab_files import _esc, _page, _check_lines

_PAIRS = [['Equilateral', 'Three equal sides'], ['Isosceles', 'At least two equal sides'], ['Scalene', 'No equal sides']]
_KEY = '<section class="key"><h2>Answer key</h2>'
_KEY_CSS = '.key{break-before:page;margin-top:2em;border-top:3px solid #146b62}'


def _pairs(items, limit=120):
    require(1 <= len(items) <= limit and all(type(row) is list and len(row) == 2 and
            all(type(s) is str and s.strip() for s in row) for row in items),
            f'Use 1–{limit} pairs of nonempty strings')


@tool('study.flashcards', 'Build an offline HTML flashcard deck with expandable answers and no scripting.',
      {'cards': _PAIRS}, {'cards': 3, 'distinctPrompts': 3})
def flashcards(cards: list, title: str = 'Flashcards') -> dict:
    _pairs(cards)
    body = ''.join(f'<details><summary>{i:02d} · {_esc(q)}</summary><p>{_esc(a)}</p></details>'
                   for i, (q,a) in enumerate(cards,1))
    return _page('flashcards',title,body,'details{padding:1.1em 1.4em;border:1px solid #cfd9e0;border-radius:8px;margin:1em 0}'
                 'details[open]{background:#f3f8fa}p,summary{white-space:pre-wrap}',
                 cards=len(cards),distinctPrompts=len({q for q,_ in cards}))


@tool('study.matching', 'Make a printable matching exercise with shuffled definitions and a separate answer key.',
      {'pairs': _PAIRS, 'seed': 1}, {'items': 3, 'key': ['C', 'A', 'B']})
def matching(pairs: list, title: str = 'Match the pairs', seed: int = 0) -> dict:
    _pairs(pairs,26)
    require(len({q for q,a in pairs}) == len({a for q,a in pairs}) == len(pairs) >= 2,
            'Use at least two distinct prompts and distinct definitions')
    order = list(range(len(pairs)))
    random.Random(seed).shuffle(order)
    letters = string.ascii_uppercase
    key = [letters[order.index(i)] for i in range(len(pairs))]
    body = '<p>Write the matching letter in each blank.</p><table><tr><th>Term</th><th>Definition</th></tr>'
    for i,j in enumerate(order):
        body += f'<tr><td>{i+1}. ____ {_esc(pairs[i][0])}</td><td>{letters[i]}. {_esc(pairs[j][1])}</td></tr>'
    body += '</table>' + _KEY + '<ol>' + ''.join(f'<li>{s}</li>' for s in key) + '</ol></section>'
    return _page('matching',title,body,_KEY_CSS,items=len(key),key=key)


@tool('study.cloze', 'Turn double-bracket spans into numbered fill-in-the-blank tasks and an answer sheet.',
      {'passage': 'The [[Earth]] orbits the [[Sun]].'}, {'answers': ['Earth', 'Sun'], 'blanks': 2})
def cloze(passage: str, title: str = 'Fill in the blanks') -> dict:
    pieces = re.split(r'\[\[([^\[\]\n]{1,120})\]\]', passage)
    answers = pieces[1::2]
    require(1 <= len(answers) <= 150 and not any('[[' in s or ']]' in s for s in pieces),
            'Mark 1–150 answers between double brackets, up to 120 characters each')
    _check_lines(answers)
    body = ''.join(_esc(s) if i%2==0 else f'<b>({i//2+1})</b> {"_"*min(24,max(8,len(s)+3))}'
                   for i,s in enumerate(pieces))
    body = '<p>' + body + '</p>' + _KEY + '<ol>' + ''.join(f'<li>{_esc(s)}</li>' for s in answers) + '</ol></section>'
    return _page('cloze',title,body,_KEY_CSS+'p{line-height:2.3;white-space:pre-wrap}',answers=answers,blanks=len(answers))


@tool('study.arithmetic', 'Generate seeded arithmetic practice with nonnegative subtraction and exact division plus answer key.',
      {'operation': 'multiply', 'count': 6, 'maximum': 1}, {'answers': [1, 1, 1, 1, 1, 1]})
def arithmetic(operation: str, count: int = 24, maximum: int = 12, seed: int = 0) -> dict:
    require(operation in ('add','subtract','multiply','divide'), 'Choose add, subtract, multiply or divide')
    require(1 <= count <= 80 and 1 <= maximum <= 999, 'Use up to 80 exercises and a maximum operand of 1–999')
    rng, problems, answers = random.Random(seed), [], []
    for _ in range(count):
        a,b = rng.randint(1,maximum),rng.randint(1,maximum)
        expr, result = {'add': (f'{a} + {b}', a+b), 'subtract': (f'{max(a,b)} − {min(a,b)}',abs(a-b)),
                        'multiply': (f'{a} × {b}',a*b), 'divide': (f'{a*b} ÷ {b}',a)}[operation]
        problems.append(f'<li>{expr} = ______</li>')
        answers.append(result)
    body = '<ol>' + ''.join(problems) + '</ol>' + _KEY + '<ol>' + ''.join(f'<li>{x}</li>' for x in answers) + '</ol></section>'
    return _page('arithmetic',operation.title() + ' practice',body,_KEY_CSS+
                 'ol{columns:2}li{padding:.7em 0;font-size:1.1em;font-variant-numeric:tabular-nums}',
                 operation=operation,answers=answers,problems=count)


@tool('study.word_search', 'Build a reproducible printable word search with eight directions and row-column solution coordinates.',
      {'words': ['SAND', 'SEA', 'SUN'], 'size': 9}, {'placed': 3, 'size': 9})
def word_search(words: list[str], size: int = 14, seed: int = 0) -> dict:
    require(5 <= size <= 22 and 1 <= len(words) <= 32 and all(re.fullmatch('[A-Za-z]+',s) and
            2 <= len(s) <= size for s in words), 'Use 1–32 alphabetic English words fitting a grid of 5–22')
    words = [w.upper() for w in words]
    require(len(set(words)) == len(words), 'Use distinct words')
    rng, grid, solution = random.Random(seed), [['']*size for _ in range(size)], []
    for word in sorted(words,key=len,reverse=True):
        options = []
        for y in range(size):
            for x in range(size):
                for dx,dy in ((1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1),(0,-1),(1,-1)):
                    endx, endy = x+dx*(len(word)-1), y+dy*(len(word)-1)
                    if not 0 <= endx < size or not 0 <= endy < size:
                        continue
                    if all(grid[y+dy*i][x+dx*i] in ('',c) for i,c in enumerate(word)):
                        options.append((x,y,dx,dy,endx,endy))
        require(options, 'Words do not fit together. Increase the grid or change the seed.')
        x,y,dx,dy,ex,ey = rng.choice(options)
        for i,c in enumerate(word):
            grid[y+dy*i][x+dx*i] = c
        solution.append([word,[y+1,x+1],[ey+1,ex+1]])
    lines = [' '.join(c or rng.choice(string.ascii_uppercase) for c in row) for row in grid]
    body = '<p>Look in all eight directions.</p><pre>' + '\n'.join(lines) + '</pre><p>' + ' · '.join(words) + '</p>'
    body += _KEY + '<p>Start and end in (row, column) order</p><ol>'
    body += ''.join(f'<li>{s} &nbsp; ({a}, {b}) → ({c}, {d})</li>' for s,(a,b),(c,d) in solution) + '</ol></section>'
    size_px = min(26,460//size)
    css = _KEY_CSS + f'pre{{font:bold {size_px}px/1.4 monospace;text-align:center;overflow:auto;color:#152f48}}'
    return _page('word-search','Word search',body,css,placed=len(words),size=size,solution=solution,grid=lines)


@tool('study.bingo', 'Create distinct vocabulary bingo boards with centered free spaces and a shuffled caller list.',
      {'terms': list('ABCDEFGHIJ'), 'side': 3, 'boards': 2}, {'boards': 2, 'termsPerBoard': 8})
def bingo(terms: list[str], side: int = 5, boards: int = 4, seed: int = 0) -> dict:
    require(side in (3,5) and 1<=boards<=24 and len(set(terms)) == len(terms) >= side*side-1 and
            all(s.strip() and len(s)<=24 for s in terms), 'Use 3 or 5 per side, 1–24 boards and enough unique short terms')
    rng, body, seen = random.Random(seed), [], set()
    for i in range(boards):
        values = tuple(rng.sample(terms,side*side-1))
        for _ in range(16):
            if values not in seen:
                break
            values = tuple(rng.sample(terms,side*side-1))
        require(values not in seen, 'Choose a different seed')
        seen.add(values)
        cells = [_esc(s) for s in values]
        cells.insert(side*side//2,'<strong>FREE</strong>')
        rows = ''.join('<tr>' + ''.join(f'<td>{s}</td>' for s in cells[j:j+side]) + '</tr>'
                       for j in range(0,len(cells),side))
        body.append(f'<section><h2>Board {i+1}</h2><table>{rows}</table></section>')
    body.append('<section><h2>Caller list</h2><ol>' +
                ''.join(f'<li>{_esc(x)}</li>' for x in rng.sample(terms,len(terms))) + '</ol></section>')
    return _page('bingo','Bingo',''.join(body),'section+section{break-before:page}td{width:20%;border:1px solid #789;'
                 'height:6em;vertical-align:middle;text-align:center}ol{columns:2}table{table-layout:fixed}',
                 boards=boards,termsPerBoard=side*side-1)


@tool('study.maze', 'Carve a seeded rectangular perfect maze using depth-first search and return the unique solution path.',
      {'width': 8, 'height': 6, 'seed': 3}, {'cells': 48, 'passages': 47})
def maze(width: int, height: int, seed: int = 0) -> dict:
    require(3 <= width <= 30 and 3 <= height <= 30, 'Use dimensions from 3 to 30')
    rng, path, parent = random.Random(seed), [(0,0)], {(0,0): None}
    while path:
        x,y = path[-1]
        options = [(a,b) for a,b in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]
                   if 0<=a<width and 0<=b<height and (a,b) not in parent]
        if not options:
            path.pop()
            continue
        nxt = rng.choice(options)
        parent[nxt] = (x,y)
        path.append(nxt)
    finish = (width-1,height-1)
    p, solution = finish, []
    while p is not None:
        solution.append(list(p))
        p = parent[p]
    solution.reverse()
    walls = [f'M0 0H{width}',f'M0 {height}H{width}',f'M0 1V{height}',f'M{width} 0V{height-1}']
    for x,y in parent:
        for a,b,segment in [(x+1,y,f'M{x+1} {y}v1'), (x,y+1,f'M{x} {y+1}h1')]:
            if (a,b) in parent and parent[a,b] != (x,y) and parent[x,y] != (a,b):
                walls.append(segment)
    data = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{(width+1)*30}" height="{(height+1)*30}" '
            f'viewBox="-.5 -.5 {width+1} {height+1}"><title>Maze · enter upper left and exit lower right</title>'
            f'<path d="{" ".join(walls)}" stroke="#16324D" stroke-width=".08" fill="none" stroke-linecap="square"/></svg>')
    return artifact('maze.svg','image/svg+xml',data,cells=len(parent),passages=len(parent)-1,solutionXY=solution)


@tool('study.rubric', 'Compute a weighted rubric grade from criterion, earned points, possible points and weight rows.',
      {'criteria': [['Ideas', 8, 10, 3], ['Style', 3, 5, 1]]}, {'percent': 75, 'weakest': ['Style']})
def rubric(criteria: list) -> dict:
    require(criteria and all(type(r) is list and len(r)==4 and type(r[0]) is str and r[0].strip() and
            all(type(v) in (int,float) for v in r[1:]) and 0<=r[1]<=r[2] and r[2]>0 and r[3]>0 for r in criteria),
            'Use criterion, earned score, possible score and positive weight')
    total = sum(r[3] for r in criteria)
    ratios = [r[1]/r[2] for r in criteria]
    points = [100*(r[3]/total)*frac for r,frac in zip(criteria,ratios)]
    return {'percent': sum(points), 'contributions': points,
            'weakest': [r[0] for r,f in zip(criteria,ratios) if f == min(ratios)]}


@tool('study.item_analysis', 'Measure multiple-choice item difficulty, answer frequencies and top versus bottom group discrimination.',
      {'key': ['A','B','C'], 'responses': [['A','B','C'],['A','B','D'],['D','D','D'],['A','D','D']]},
      {'scores': [3,2,0,1], 'fractionCorrect': [.75,.5,.25]})
def item_analysis(key: list[str], responses: list[list[str]]) -> dict:
    from collections import Counter
    require(key and len(responses) >= 4 and all(len(row)==len(key) for row in responses),
            'Provide at least four complete response rows of the same length as the answer key')
    _check_lines(key)
    scores = [sum(a==b for a,b in zip(row,key)) for row in responses]
    order = sorted(range(len(scores)),key=scores.__getitem__)
    k = max(1,round(len(scores)*.27))
    low, high = order[:k], order[-k:]
    frequencies, ratios, discrimination = [], [], []
    for target, answers in zip(key,zip(*responses)):
        frequencies.append(dict(Counter(answers)))
        ratios.append(answers.count(target)/len(answers))
        discrimination.append((sum(answers[i]==target for i in high)-sum(answers[i]==target for i in low))/k)
    return {'scores': scores,'fractionCorrect': ratios,'discrimination': discrimination,
            'frequencies': frequencies,'groupSize': k,'tieRule': 'input order'}


@tool('study.review', 'Plan spaced repetition intervals with the SM-2 algorithm from sequential recall ratings of zero to five.',
      {'ratings': [5,4,5]}, {'intervals': [1,6,16], 'streak': 3})
def review(ratings: list[int]) -> dict:
    require(ratings and min(ratings)>=0 and max(ratings)<=5, 'Use scores 0–5')
    ease, streak, days, intervals = 2.5,0,0,[]
    for rating in ratings:
        if rating >= 3:
            streak += 1
            days = 1 if streak == 1 else 6 if streak == 2 else math.ceil(days*ease)
        else:
            streak,days = 0,1
        ease = round(max(1.3,ease + .1 - (5-rating)*(.08+(5-rating)*.02)), 4)
        require(days<=10**9,'Review interval exceeds the supported range')
        intervals.append(days)
    return {'intervals':intervals,'nextDays':days,'ease':ease,'streak':streak}


@tool('study.grade_target', 'Calculate the final exam score needed for a target weighted course grade using percentages.',
      {'current': 84, 'target': 88, 'examWeight': 25}, {'needed': 100, 'attainable': True})
def grade_target(current: float, target: float, examWeight: float) -> dict:
    require(0<=current<=100 and 0<=target<=100 and 1e-6<=examWeight<=100, 'Use percentages with positive exam weight')
    base = current*(100-examWeight)/100
    raw = (target-base)*100/examWeight
    return {'needed': max(0,raw), 'attainable': raw<=100+1e-10, 'secured': base>=target, 'bestGrade': base+examWeight}


@tool('study.groups', 'Balance classroom groups by prior score using a deterministic serpentine allocation.',
      {'names': ['A','B','C','D','E','F'], 'scores': [6,5,4,3,2,1], 'teams': 2},
      {'groups': [['A','D','E'],['B','C','F']]})
def groups(names: list[str], scores: list[float], teams: int) -> dict:
    _check_lines(names)
    require(len(names)==len(scores)==len(set(names)) and 2<=teams<=len(names),
            'Match unique names with scores and request two or more nonempty groups')
    result, totals = [[] for _ in range(teams)], [0]*teams
    for j,i in enumerate(sorted(range(len(names)),key=lambda k:-scores[k])):
        round_no,pos = divmod(j,teams)
        t = teams-pos-1 if round_no%2 else pos
        result[t].append(names[i])
        totals[t] += scores[i]
    return {'groups': result, 'means': [v/len(r) for v,r in zip(totals,result)]}


def _a4(name, title, content, **metadata):
    data = ('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" '
            f'font-family="sans-serif"><title>{_esc(title)}</title>{content}</svg>')
    return artifact(name+'.svg','image/svg+xml',data,**metadata)


@tool('print.graph_paper', 'Produce A4 graph paper as SVG with exact millimetre grid spacing and periodic heavier lines.',
      {'spacing': 5, 'majorEvery': 5}, {'columns': 38,'rows': 55})
def graph_paper(spacing: float = 5, majorEvery: int = 5, margin: float = 10) -> dict:
    require(1<=spacing<=35 and 1<=majorEvery<=20 and 5<=margin<=50, 'Check spacing, interval and margin')
    nx,ny = int((210-2*margin)/spacing),int((297-2*margin)/spacing)
    x,y = (210-nx*spacing)/2,(297-ny*spacing)/2
    paths = [[],[]]
    for i in range(nx+1):
        paths[int(i%majorEvery==0)].append(f'M{x+i*spacing:.4f} {y:.4f}v{ny*spacing:.4f}')
    for i in range(ny+1):
        paths[int(i%majorEvery==0)].append(f'M{x:.4f} {y+i*spacing:.4f}h{nx*spacing:.4f}')
    content = ''.join(f'<path d="{" ".join(p)}" stroke="{c}" stroke-width="{w}"/>' for p,c,w in
                      zip(paths,['#B1C8D3','#608CA5'],[.12,.21]))
    return _a4('graph-paper','Graph paper',content,columns=nx,rows=ny,spacingMm=spacing)


@tool('print.storyboard', 'Lay out a printable A4 storyboard with correctly proportioned frames and shot notes.',
      {'shots': 6,'ratio': 1.77777777778}, {'frames': 6,'columns': 2})
def storyboard(shots: int = 6, ratio: float = 16/9) -> dict:
    require(2<=shots<=12 and .5<=ratio<=3, 'Use 2–12 shots and a width to height ratio of 0.5–3')
    cols = 2 if shots<=8 else 3
    w,h = 190/cols,260/math.ceil(shots/cols)
    fw = min(w-7,(h-24)*ratio)
    fh = fw/ratio
    parts = ['<text x="13" y="17" font-size="6" fill="#182D46">Storyboard</text>']
    for i in range(shots):
        x,y = 13+i%cols*w,27+i//cols*h
        parts.extend([f'<rect x="{x}" y="{y}" width="{fw}" height="{fh}" fill="white" stroke="#334455" stroke-width=".4"/>',
                      f'<text x="{x}" y="{y+fh+6}" font-size="3">Shot {i+1:02d}</text>',
                      f'<path d="M{x} {y+fh+10}h{w-7}M{x} {y+fh+16}h{w-7}" stroke="#91A3B7" stroke-width=".2"/>'])
    return _a4('storyboard','Storyboard',''.join(parts),frames=shots,columns=cols,frameMm=[fw,fh])


@tool('print.cornell', 'Generate an A4 Cornell note sheet with a cue margin, ruled notes and a separate summary panel.',
      {'cueWidth': 56, 'ruling': 8}, {'noteLines': 24})
def cornell(cueWidth: float = 56, ruling: float = 8) -> dict:
    require(35<=cueWidth<=95 and 5<=ruling<=15, 'Choose a cue column of 35–95 mm and line spacing of 5–15 mm')
    n = int(192/ruling)
    data = ['<g fill="#18324D" font-size="4"><text x="12" y="17">Topic</text><text x="155" y="17">Date</text>',
            f'<text x="12" y="35">Cues</text><text x="{16+cueWidth}" y="35">Notes</text>',
            '<text x="12" y="246">Summary</text></g>',
            f'<path d="M12 23H198M{12+cueWidth} 23V237M12 237H198" stroke="#416B80" stroke-width=".4"/>']
    lines = [f'M{16+cueWidth} {39+i*ruling}H198' for i in range(1,n+1)]
    lines += [f'M12 {248+i*ruling}H198' for i in range(1,int(37/ruling)+1)]
    data.append(f'<path d="{" ".join(lines)}" stroke="#B8CBD8" stroke-width=".2"/>')
    return _a4('notes','Cornell notes',''.join(data),noteLines=n,summaryLines=len(lines)-n)


@tool('print.labels', 'Lay out multiline address or inventory labels on an A4 sheet with cut guides and a starting offset.',
      {'labels': ['Oak\nBox A','Pine\nBox B'], 'columns': 3, 'rows': 8, 'offset': 2},
      {'firstCell': [1,3], 'lastCell': [2,1]})
def labels(labels: list[str], columns: int = 3, rows: int = 8, offset: int = 0) -> dict:
    require(1<=columns<=5 and 1<=rows<=16 and offset>=0 and offset+len(labels)<=columns*rows,
            'Use 1–5 columns, 1–16 rows and fit all labels after the offset')
    _check_lines(labels)
    w,h = 190/columns,277/rows
    parts = []
    for j,s in enumerate(labels,offset):
        y,x = 10+(j//columns)*h,10+(j%columns)*w
        lines = s.splitlines()
        require(len(lines)<=int((h-4)/4.4) and all(len(line)*2.25<=w-6 for line in lines), 'Shorten label text')
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="#A9B8C1" stroke-width=".1"/>')
        for k,line in enumerate(lines):
            parts.append(f'<text x="{x+3}" y="{y+6+k*4.4}" font-family="monospace" font-size="3.4">{_esc(line)}</text>')
    def cell(j):
        return [j//columns+1,j%columns+1]
    return _a4('labels','Labels',''.join(parts),firstCell=cell(offset),lastCell=cell(offset+len(labels)-1),labels=len(labels))


@tool('print.booklet', 'Impose sequential pages into saddle-stitched booklet sheet pairs with trailing blank pages.',
      {'pages': 7}, {'sheets': 2, 'front': [[None,1],[6,3]], 'back': [[2,7],[4,5]]})
def booklet(pages: int) -> dict:
    require(1<=pages<=1024, 'Use 1–1024 pages')
    n = 4*math.ceil(pages/4)
    def pair(a,b):
        return [p if p<=pages else None for p in (a,b)]
    return {'sheets': n//4,'blanks': n-pages,
            'front':[pair(n-i,1+i) for i in range(0,n//2,2)],
            'back':[pair(i+2,n-i-1) for i in range(0,n//2,2)]}


@tool('print.sheet_yield', 'Compare straight and rotated print runs with margins, bleed and gutters in millimetres.',
      {'width': 210,'height': 297,'itemWidth': 90,'itemHeight': 50,'margin': 5},
      {'perSheet': 12, 'rotated': True})
def sheet_yield(width: float, height: float, itemWidth: float, itemHeight: float, margin: float = 0,
                gap: float = 0, bleed: float = 0) -> dict:
    require(min(width,height,itemWidth,itemHeight)>=.1 and min(margin,gap,bleed)>=0 and
            max(width,height,itemWidth,itemHeight)<=100000 and min(width,height)>2*margin,
            'Supply physical sizes of 0.1–100000 mm and nonnegative margins, gap and bleed')
    def fit(a,b):
        cols = math.floor((width-2*margin+gap)/(a+gap+2*bleed)+1e-10)
        rows = math.floor((height-2*margin+gap)/(b+gap+2*bleed)+1e-10)
        return cols*rows,cols,rows
    standard,rotated = fit(itemWidth,itemHeight),fit(itemHeight,itemWidth)
    count,nx,ny = rotated if rotated[0]>standard[0] else standard
    return {'perSheet':count,'rotated':rotated[0]>standard[0],'columns':nx,'rows':ny,
            'trimmedAreaFraction':count*itemWidth*itemHeight/(width*height)}


@tool('print.resolution', 'Compute effective PPI and crop dimensions for a raster image filling a physical print size.',
      {'pixelWidth':3000,'pixelHeight':2000,'widthMm':254,'heightMm':127}, {'ppi':300,'cropPixels':[3000,1500]})
def resolution(pixelWidth: int, pixelHeight: int, widthMm: float, heightMm: float, targetPpi: float = 300) -> dict:
    require(min(pixelWidth,pixelHeight)>0 and .1<=min(widthMm,heightMm) and 1<=targetPpi<=9600,
            'Use positive pixels, dimensions of at least 0.1 mm and 1–9600 PPI')
    scale = min(pixelWidth/widthMm,pixelHeight/heightMm)
    return {'ppi':scale*25.4,'cropPixels':[round(scale*widthMm),round(scale*heightMm)],
            'requiredPixels':[math.ceil(mm*targetPpi/25.4) for mm in (widthMm,heightMm)],
            'meetsTarget':scale*25.4>=targetPpi-1e-9}


@tool('print.spine', 'Size a perfect-bound paperback cover spread from page count, paper caliper and bleed.',
      {'pages': 200,'trimWidth': 150,'trimHeight': 220,'microns': 100,'bleed': 3},
      {'spineMm': 10,'spreadMm': [316,226]})
def spine(pages: int, trimWidth: float, trimHeight: float, microns: float, bleed: float = 3) -> dict:
    require(2<=pages<=10000 and pages%2==0 and 10<=microns<=1000 and min(trimWidth,trimHeight)>0 and bleed>=0,
            'Use even page count, positive trim sizes and paper thickness in microns')
    spine = pages/2*microns/1000
    return {'spineMm':spine,'spreadMm':[trimWidth*2+spine+2*bleed, trimHeight+2*bleed],
            'foldsMm':[bleed+trimWidth,bleed+trimWidth+spine],'sheets':pages//2}


@tool('print.type_scale', 'Build a modular typography scale in CSS pixels and rem with line heights aligned to a baseline grid.',
      {'base': 16, 'ratio': 1.25, 'below': 1, 'above': 2}, {'sizesPx': [12.8,16,20,25]})
def type_scale(base: float, ratio: float, below: int = 2, above: int = 5, grid: float = 4) -> dict:
    require(6<=base<=128 and 1<ratio<=2 and 0<=below<=8 and 0<=above<=12 and 1<=grid<=64,
            'Use a 6–128 px base, ratio above one and at most two, 0–8 lower and 0–12 upper steps')
    sizes = [round(base*ratio**i,4) for i in range(-below,above+1)]
    return {'sizesPx':sizes,'rem':[round(x/base,5) for x in sizes],
            'lineHeightsPx':[math.ceil((x*1.4)/grid)*grid for x in sizes]}


@tool('print.columns', 'Plan equal page columns and estimate text capacity from gutter, margins, average glyph width and leading.',
      {'width': 210, 'height': 297, 'columns': 2, 'margin': 20,'gutter': 6,'glyphMm': 2,'leadingMm': 5},
      {'columnWidth':82,'linesPerColumn':51,'charactersPerLine':41})
def columns(width: float, height: float, columns: int, margin: float, gutter: float,
            glyphMm: float, leadingMm: float) -> dict:
    require(1<=columns<=24 and min(margin,gutter)>=0 and min(glyphMm,leadingMm)>=.05,
            'Use valid column count, nonnegative spacing and positive type metrics')
    col = (width-2*margin-(columns-1)*gutter)/columns
    chars,lines = math.floor(col/glyphMm),math.floor((height-2*margin)/leadingMm)
    require(min(chars,lines)>0, 'No text fits the requested layout')
    return {'columnWidth':col,'charactersPerLine':chars,'linesPerColumn':lines,
            'capacity':chars*lines*columns,'columnStarts':[margin+i*(col+gutter) for i in range(columns)]}
