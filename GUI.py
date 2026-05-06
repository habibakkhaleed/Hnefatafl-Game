import tkinter as tk
from tkinter import font as tkfont
import math, copy, threading

EMPTY = 'empty'; ATTACKER = 'attacker'; DEFENDER = 'defender'; KING = 'king'
SIZE  = 9
CORNERS = {(0,0),(0,8),(8,0),(8,8)}
THRONE  = (4,4)

def rc(r,c):        return r*SIZE+c
def initial_board():
    rows = [
        [E,E,E,A,A,A,E,E,E],
        [E,E,E,E,A,E,E,E,E],
        [E,E,E,E,D,E,E,E,E],
        [A,E,E,E,D,E,E,E,A],
        [A,A,D,D,K,D,D,A,A],
        [A,E,E,E,D,E,E,E,A],
        [E,E,E,E,D,E,E,E,E],
        [E,E,E,E,A,E,E,E,E],
        [E,E,E,A,A,A,E,E,E],
    ]
    return [c for row in rows for c in row]

E=EMPTY; A=ATTACKER; D=DEFENDER; K=KING

def get_cell(board,r,c):  return board[rc(r,c)]
def set_cell(board,r,c,p):
    b=board[:]; b[rc(r,c)]=p; return b
def in_bounds(r,c): return 0<=r<SIZE and 0<=c<SIZE

def find_king(board):
    for i,p in enumerate(board):
        if p==KING: return divmod(i,SIZE)
    return None,None

# ── move validation (mirrors validmove/ispathclear/checkif*) ──
def path_clear(board,r1,c1,r2,c2):
    if r1==r2:
        step=1 if c2>c1 else -1
        for c in range(c1+step,c2,step):
            if board[rc(r1,c)]!=EMPTY: return False
    else:
        step=1 if r2>r1 else -1
        for r in range(r1+step,r2,step):
            if board[rc(r,c1)]!=EMPTY: return False
    return True

def valid_move(board,r1,c1,r2,c2):
    if not(in_bounds(r1,c1) and in_bounds(r2,c2)): return False
    p=board[rc(r1,c1)]
    if p==EMPTY: return False
    if r1!=r2 and c1!=c2: return False
    if r1==r2 and c1==c2: return False
    if board[rc(r2,c2)]!=EMPTY: return False
    if (r2,c2) in CORNERS and p!=KING: return False
    if (r2,c2)==THRONE    and p!=KING: return False
    return path_clear(board,r1,c1,r2,c2)

# ── captures (exactly mirrors Prolog opponent/sameSide custodial rules) ──
def _is_opponent(mover, piece):
    if mover == ATTACKER:
        return piece in (DEFENDER, KING)
    return piece == ATTACKER

def _is_anvil(mover, board, r, c):
    """Far square counts as same-side anvil for a capture."""
    if not in_bounds(r, c):
        return False
    cell = board[rc(r, c)]
    if mover == ATTACKER:
        return cell == ATTACKER or (r,c) in CORNERS or (r,c) == THRONE
    else:
        return cell in (DEFENDER, KING) or (r,c) in CORNERS

def _king_blocked(board, r, c):
    if not in_bounds(r, c): return True
    cell = board[rc(r, c)]
    return (cell == ATTACKER or (r,c) in CORNERS
            or ((r,c) == THRONE and cell == EMPTY))

def apply_captures(board, r, c):
    p = board[rc(r, c)]
    for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
        nr, nc   = r+dr,   c+dc
        nr2, nc2 = r+2*dr, c+2*dc
        if not in_bounds(nr, nc): continue
        cap = board[rc(nr, nc)]
        if cap == EMPTY: continue
        if not _is_opponent(p, cap): continue
        if cap == KING:
            sides = [(nr+d,nc+e) for d,e in [(-1,0),(1,0),(0,-1),(0,1)]]
            if all(_king_blocked(board,sr,sc) for sr,sc in sides):
                board = set_cell(board, nr, nc, EMPTY)
        else:
            if _is_anvil(p, board, nr2, nc2):
                board = set_cell(board, nr, nc, EMPTY)
    return board

def apply_move(board,r1,c1,r2,c2):
    p=board[rc(r1,c1)]
    b=set_cell(board,r1,c1,EMPTY)
    b=set_cell(b,r2,c2,p)
    b=apply_captures(b,r2,c2)
    return b

def piece_owner(p):
    return ATTACKER if p==ATTACKER else DEFENDER

def generate_moves(board,side):
    moves=[]
    for i,p in enumerate(board):
        if p==EMPTY: continue
        owner = ATTACKER if p==ATTACKER else DEFENDER
        if owner!=side: continue
        r1,c1=divmod(i,SIZE)
        for r2 in range(SIZE):
            for c2 in range(SIZE):
                if valid_move(board,r1,c1,r2,c2):
                    moves.append((r1,c1,r2,c2))
    return moves

def is_blocked(board,r,c):
    if not in_bounds(r,c): return True
    cell=board[rc(r,c)]
    if cell==ATTACKER: return True
    if (r,c) in CORNERS: return True
    if (r,c)==THRONE: return True
    return False

def check_win(board):
    kr,kc=find_king(board)
    if kr is None: return ATTACKER
    if (kr,kc) in CORNERS: return DEFENDER
    dirs=[(-1,0),(1,0),(0,-1),(0,1)]
    if all(is_blocked(board,kr+dr,kc+dc) for dr,dc in dirs):
        return ATTACKER                
    return None

DEPTH_MAP={'Easy':1,'Medium':3,'Hard':5}

def king_dist_to_corner(board):
    kr,kc=find_king(board)
    if kr is None: return 0
    return min(kr+kc, kr+(8-kc), (8-kr)+kc, (8-kr)+(8-kc))

def king_mobility(board):
    kr,kc=find_king(board)
    if kr is None: return 0
    return sum(1 for r2 in range(SIZE) for c2 in range(SIZE)
               if valid_move(board,kr,kc,r2,c2))

def attackers_near_king(board):
    kr,kc=find_king(board)
    if kr is None: return 0
    return sum(1 for dr,dc in [(-1,0),(1,0),(0,-1),(0,1)]
               if in_bounds(kr+dr,kc+dc) and board[rc(kr+dr,kc+dc)]==ATTACKER)

def evaluate(board):
    w=check_win(board)
    if w==ATTACKER: return  100000
    if w==DEFENDER: return -100000
    a=board.count(ATTACKER)
    d=board.count(DEFENDER)+(1 if KING in board else 0)
    dist=king_dist_to_corner(board)
    mob=king_mobility(board)
    near=attackers_near_king(board)
    return a*10 - d*15 + dist*8 - mob*4 + near*6

def alphabeta(board,depth,player,alpha,beta):
    w=check_win(board)
    if w or depth==0: return evaluate(board),None
    moves=generate_moves(board,player)
    if not moves: return evaluate(board),None
    opp=DEFENDER if player==ATTACKER else ATTACKER
    best_move=moves[0]
    if player==ATTACKER:
        best_val=-10**9
        for m in moves:
            nb=apply_move(board,*m)
            val,_=alphabeta(nb,depth-1,opp,alpha,beta)
            if val>best_val: best_val,best_move=val,m
            alpha=max(alpha,val)
            if beta<=alpha: break
        return best_val,best_move
    else:
        best_val=10**9
        for m in moves:
            nb=apply_move(board,*m)
            val,_=alphabeta(nb,depth-1,opp,alpha,beta)
            if val<best_val: best_val,best_move=val,m
            beta=min(beta,val)
            if beta<=alpha: break
        return best_val,best_move

def best_move_ai(board,player,depth):
    _,m=alphabeta(board,depth,player,-10**9,10**9)
    return m

BG          = '#1a1209'  
PANEL_BG    = '#0f0b06'
BOARD_LIGHT = '#d4a96a'    
BOARD_DARK  = '#b8864e'     
CORNER_CLR  = '#2d5a1b'      
THRONE_CLR  = '#5a1b2d'     
BORDER_CLR  = '#3d2a0a'
SELECT_CLR  = '#f0e040'
DOT_CLR     = '#40e0a0'
TEXT_GOLD   = '#e8c878'
TEXT_DIM    = '#8a7050'
TEXT_WHITE  = '#f5ecd7'

ATK_FILL    = '#c0392b'     
ATK_OUTLINE = '#8b0000'
DEF_FILL    = '#2471a3'      
DEF_OUTLINE = '#154360'
KING_FILL   = '#d4ac0d'      
KING_OUTLINE= '#7d6608'
KING_INNER  = '#f9e79f'

CELL   = 62
PAD    = 36
BPIX   = CELL*SIZE + 2*PAD   


class SetupScreen(tk.Frame):
    """Intro screen — choose side & difficulty (mirrors startGame in Prolog)."""

    def __init__(self, master, on_start):
        super().__init__(master, bg=BG)
        self.on_start = on_start
        self._build()

    def _build(self):
        tk.Frame(self, bg='#3d2a0a', height=4).pack(fill='x')

        tk.Label(self, text='⚔  HNEFATAFL  ⚔', font=('Georgia', 26, 'bold'),
                 bg=BG, fg=TEXT_GOLD).pack(pady=(18, 0))
        tk.Label(self, text="The Viking King's Table", font=('Georgia', 10, 'italic'),
                 bg=BG, fg=TEXT_DIM).pack(pady=(2, 14))

        card = tk.Frame(self, bg='#1f1610', padx=36, pady=18)
        card.pack(padx=50, pady=(0, 10))

        tk.Frame(card, bg=TEXT_GOLD, height=1).pack(fill='x', pady=(0, 14))

        tk.Label(card, text='CHOOSE YOUR SIDE', font=('Georgia', 10, 'bold'),
                 bg='#1f1610', fg=TEXT_GOLD).pack()
        tk.Label(card, text='Attackers move first', font=('Georgia', 8),
                 bg='#1f1610', fg=TEXT_DIM).pack(pady=(1, 8))

        self.side_var = tk.StringVar(value=ATTACKER)
        sides_frame = tk.Frame(card, bg='#1f1610')
        sides_frame.pack(pady=(0, 12))

        self._side_btn(sides_frame, '⚔  ATTACKER', ATTACKER, ATK_FILL, 0)
        tk.Label(sides_frame, text='vs', font=('Georgia', 10, 'italic'),
                 bg='#1f1610', fg=TEXT_DIM).grid(row=0, column=1, padx=12)
        self._side_btn(sides_frame, '🛡  DEFENDER', DEFENDER, DEF_FILL, 2)

        tk.Frame(card, bg='#3d2a0a', height=1).pack(fill='x', pady=(0, 12))

        tk.Label(card, text='DIFFICULTY', font=('Georgia', 10, 'bold'),
                 bg='#1f1610', fg=TEXT_GOLD).pack()
        self.diff_var = tk.StringVar(value='Medium')
        diff_frame = tk.Frame(card, bg='#1f1610')
        diff_frame.pack(pady=8)
        for i, (d, desc) in enumerate([('Easy', 'Depth 1'), ('Medium', 'Depth 3'), ('Hard', 'Depth 5')]):
            self._diff_btn(diff_frame, d, desc, i)

        tk.Frame(card, bg=TEXT_GOLD, height=1).pack(fill='x', pady=(12, 0))

        leg = tk.Frame(card, bg='#1f1610')
        leg.pack(pady=10)
        tk.Label(leg, text='PIECES:', font=('Georgia', 8, 'bold'),
                 bg='#1f1610', fg=TEXT_DIM).grid(row=0, column=0, padx=(0, 8))
        for col, (sym, color, label) in enumerate([
            ('▣', ATK_FILL,  'Attacker'),
            ('●', DEF_FILL,  'Defender'),
            ('★', KING_FILL, 'King'),
        ], start=1):
            tk.Label(leg, text=f'{sym} {label}', font=('Georgia', 9),
                     bg='#1f1610', fg=color).grid(row=0, column=col, padx=10)

        tk.Frame(card, bg='#3d2a0a', height=1).pack(fill='x', pady=(10, 0))

        self.start_btn = tk.Button(card, text='▶   BEGIN GAME',
                                   font=('Georgia', 12, 'bold'),
                                   bg=CORNER_CLR, fg=TEXT_WHITE,
                                   activebackground='#3d7a28', activeforeground='white',
                                   relief='flat', cursor='hand2', bd=0,
                                   padx=30, pady=10,
                                   command=self._start)
        self.start_btn.pack(pady=16)

        tk.Frame(self, bg='#3d2a0a', height=4).pack(fill='x', side='bottom')

    def _side_btn(self, parent, label, value, color, col):
        var = self.side_var
        btn = tk.Button(parent, text=label, font=('Georgia',10,'bold'),
                        width=13, relief='flat', cursor='hand2', bd=0,
                        padx=10, pady=8,
                        command=lambda v=value: (var.set(v), self._refresh_sides()))
        btn.grid(row=0, column=col)
        setattr(self, f'_sbtn_{value}', btn)
        self._refresh_sides()

    def _refresh_sides(self):
        for val, color in [(ATTACKER,ATK_FILL),(DEFENDER,DEF_FILL)]:
            btn = getattr(self, f'_sbtn_{val}', None)
            if btn:
                sel = (self.side_var.get()==val)
                btn.configure(bg=color if sel else '#2a2015',
                               fg=TEXT_WHITE if sel else TEXT_DIM)

    def _diff_btn(self, parent, label, desc, col):
        var = self.diff_var
        f = tk.Frame(parent, bg='#1f1610')
        f.grid(row=0, column=col, padx=8)
        btn = tk.Button(f, text=label, font=('Georgia',10,'bold'),
                        width=8, relief='flat', cursor='hand2', bd=0,
                        padx=6, pady=6,
                        command=lambda l=label: (var.set(l), self._refresh_diff()))
        btn.pack()
        tk.Label(f, text=desc, font=('Georgia',7), bg='#1f1610', fg=TEXT_DIM).pack()
        setattr(self, f'_dbtn_{label}', btn)
        self._refresh_diff()

    def _refresh_diff(self):
        for d in ('Easy','Medium','Hard'):
            btn = getattr(self, f'_dbtn_{d}', None)
            if btn:
                sel = (self.diff_var.get()==d)
                btn.configure(bg=TEXT_GOLD if sel else '#2a2015',
                               fg=BG if sel else TEXT_DIM)

    def _start(self):
        side = self.side_var.get()
        diff = self.diff_var.get()
        self.on_start(side, diff)


class GameScreen(tk.Frame):
    """Main game screen — follows gameLoop → humanTurn / computerTurn flow."""

    def __init__(self, master, human_side, difficulty, on_menu):
        super().__init__(master, bg=BG)
        self.human_side = human_side
        self.comp_side  = DEFENDER if human_side==ATTACKER else ATTACKER
        self.depth      = DEPTH_MAP[difficulty]
        self.on_menu    = on_menu

        self.board      = initial_board()
        self.cur_turn   = ATTACKER          # attackers always go first (Prolog: gameLoop)
        self.selected   = None
        self.targets    = []
        self.game_over  = False
        self.thinking   = False
        self.move_count = 0

        self._build()
        self._draw_board()
        self._update_hud()

        if self.cur_turn == self.comp_side:
            self.after(600, self._computer_turn)

    def _build(self):
        hud = tk.Frame(self, bg=PANEL_BG, height=56)
        hud.pack(fill='x')
        hud.pack_propagate(False)

        tk.Button(hud, text='← Menu', font=('Georgia',9),
                  bg='#2a1f10', fg=TEXT_DIM, relief='flat', bd=0,
                  activebackground='#3a2f20', cursor='hand2',
                  padx=12, pady=6, command=self.on_menu).pack(side='left',padx=8,pady=8)

        self.turn_frame = tk.Frame(hud, bg=PANEL_BG)
        self.turn_frame.pack(side='left', expand=True)

        self.turn_icon  = tk.Label(self.turn_frame, text='', font=('Georgia',20),
                                   bg=PANEL_BG, fg=TEXT_GOLD)
        self.turn_icon.pack(side='left', padx=(0,6))
        self.turn_label = tk.Label(self.turn_frame, text='', font=('Georgia',13,'bold'),
                                   bg=PANEL_BG, fg=TEXT_GOLD)
        self.turn_label.pack(side='left')
        self.turn_sub   = tk.Label(self.turn_frame, text='', font=('Georgia',9,'italic'),
                                   bg=PANEL_BG, fg=TEXT_DIM)
        self.turn_sub.pack(side='left', padx=8)

        self.move_lbl = tk.Label(hud, text='Move 0', font=('Georgia',9),
                                 bg=PANEL_BG, fg=TEXT_DIM)
        self.move_lbl.pack(side='right', padx=16)

        mid = tk.Frame(self, bg=BG)
        mid.pack(fill='both', expand=True)

        self.canvas = tk.Canvas(mid, width=BPIX, height=BPIX,
                                bg=BG, highlightthickness=0)
        self.canvas.pack(side='left', padx=(16,0), pady=12)
        self.canvas.bind('<Button-1>', self._on_click)

        side = tk.Frame(mid, bg=PANEL_BG, width=196)
        side.pack(side='left', fill='y', padx=12, pady=12)
        side.pack_propagate(False)
        self._build_side_panel(side)

    def _build_side_panel(self, parent):
        tk.Label(parent, text='BOARD STATUS', font=('Georgia',10,'bold'),
                 bg=PANEL_BG, fg=TEXT_GOLD).pack(pady=(18,4))
        tk.Frame(parent, bg=TEXT_GOLD, height=1).pack(fill='x', padx=12)

        counts = tk.Frame(parent, bg=PANEL_BG)
        counts.pack(pady=14, padx=12, fill='x')

        for i,(label,color,attr) in enumerate([
            ('Attackers', ATK_FILL, 'atk_count'),
            ('Defenders', DEF_FILL, 'def_count'),
        ]):
            row = tk.Frame(counts, bg=PANEL_BG)
            row.pack(fill='x', pady=3)
            tk.Label(row, text='●', font=('Georgia',14), bg=PANEL_BG, fg=color
                     ).pack(side='left')
            tk.Label(row, text=label, font=('Georgia',9), bg=PANEL_BG, fg=TEXT_DIM
                     ).pack(side='left', padx=6)
            lbl = tk.Label(row, text='—', font=('Georgia',11,'bold'),
                           bg=PANEL_BG, fg=TEXT_WHITE)
            lbl.pack(side='right')
            setattr(self, attr, lbl)

        tk.Frame(parent, bg='#3d2a0a', height=1).pack(fill='x', padx=12)

        king_f = tk.Frame(parent, bg=PANEL_BG)
        king_f.pack(pady=10, padx=12, fill='x')
        tk.Label(king_f, text='★', font=('Georgia',18), bg=PANEL_BG, fg=KING_FILL
                 ).pack(side='left')
        right_k = tk.Frame(king_f, bg=PANEL_BG)
        right_k.pack(side='left', padx=8)
        tk.Label(right_k, text='King', font=('Georgia',9), bg=PANEL_BG, fg=TEXT_DIM).pack(anchor='w')
        self.king_pos_lbl = tk.Label(right_k, text='—', font=('Georgia',9,'bold'),
                                     bg=PANEL_BG, fg=TEXT_WHITE)
        self.king_pos_lbl.pack(anchor='w')

        tk.Frame(parent, bg='#3d2a0a', height=1).pack(fill='x', padx=12)

        tk.Label(parent, text='LAST MOVE', font=('Georgia',9,'bold'),
                 bg=PANEL_BG, fg=TEXT_GOLD).pack(pady=(12,2))
        self.last_move_lbl = tk.Label(parent, text='—', font=('Georgia',9),
                                      bg=PANEL_BG, fg=TEXT_DIM, wraplength=160)
        self.last_move_lbl.pack(pady=(0,10))

        tk.Frame(parent, bg='#3d2a0a', height=1).pack(fill='x', padx=12)

        diff_name = {1:'Easy',3:'Medium',5:'Hard'}[self.depth]
        tk.Label(parent, text='DIFFICULTY', font=('Georgia',9,'bold'),
                 bg=PANEL_BG, fg=TEXT_GOLD).pack(pady=(12,2))
        tk.Label(parent, text=diff_name, font=('Georgia',11,'bold'),
                 bg=PANEL_BG, fg=TEXT_WHITE).pack()

        tk.Frame(parent, bg='#3d2a0a', height=1).pack(fill='x', padx=12, pady=12)

        # Legend
        tk.Label(parent, text='LEGEND', font=('Georgia',9,'bold'),
                 bg=PANEL_BG, fg=TEXT_GOLD).pack()
        for sym,color,txt in [('▣',ATK_FILL,'Attacker'),('●',DEF_FILL,'Defender'),
                               ('★',KING_FILL,'King (escape!)'),
                               ('■',CORNER_CLR,'Corner (goal)'),
                               ('■',THRONE_CLR,'Throne')]:
            row = tk.Frame(parent, bg=PANEL_BG)
            row.pack(fill='x', padx=14, pady=1)
            tk.Label(row, text=sym, font=('Georgia',12), bg=PANEL_BG, fg=color
                     ).pack(side='left')
            tk.Label(row, text=txt, font=('Georgia',8), bg=PANEL_BG, fg=TEXT_DIM
                     ).pack(side='left', padx=5)

        self.status_lbl = tk.Label(parent, text='', font=('Georgia',9,'italic'),
                                   bg=PANEL_BG, fg='#40e0a0', wraplength=160,
                                   justify='center')
        self.status_lbl.pack(pady=16, padx=8)

    def _draw_board(self):
        c = self.canvas
        c.delete('all')

        c.create_rectangle(PAD-4, PAD-4, PAD+SIZE*CELL+4, PAD+SIZE*CELL+4,
                           fill=BORDER_CLR, outline='#6b4a1a', width=2)

        for r in range(SIZE):
            for col in range(SIZE):
                x1=PAD+col*CELL; y1=PAD+r*CELL
                x2=x1+CELL;      y2=y1+CELL

                if (r,col) in CORNERS:
                    fill=CORNER_CLR
                elif (r,col)==THRONE:
                    fill=THRONE_CLR
                elif (r+col)%2==0:
                    fill=BOARD_LIGHT
                else:
                    fill=BOARD_DARK

                c.create_rectangle(x1,y1,x2,y2, fill=fill, outline='#2f2f2f', width=1)

                if self.selected==(r,col):
                    c.create_rectangle(x1+2,y1+2,x2-2,y2-2,
                                       outline=SELECT_CLR, fill='', width=3)

                if (r,col) in self.targets:
                    cx,cy=x1+CELL//2,y1+CELL//2
                    c.create_oval(cx-9,cy-9,cx+9,cy+9,
                                  fill=DOT_CLR, outline='', stipple='')
                    c.create_oval(cx-5,cy-5,cx+5,cy+5,
                                  fill='#0a2a1a', outline='')

                p=self.board[rc(r,col)]
                if p!=EMPTY:
                    self._draw_piece(c,x1,y1,p,(r,col)==self.selected)

        for i in range(SIZE):
            x=PAD+i*CELL+CELL//2
            c.create_text(x, PAD//2, text=str(i),
                          fill=TEXT_DIM, font=('Georgia',10,'bold'))
            c.create_text(PAD//2-4, PAD+i*CELL+CELL//2, text=str(i),
                          fill=TEXT_DIM, font=('Georgia',10,'bold'))

    def _draw_piece(self, c, x1, y1, piece, selected=False):
        m=9; cx=x1+CELL//2; cy=y1+CELL//2
        x2=x1+CELL; y2=y1+CELL

        if piece==KING:
            r_out=CELL//2-m; r_in=r_out//2
            pts=[]
            for i in range(10):
                ang=math.radians(i*36-90)
                rv=r_out if i%2==0 else r_in
                pts+=[cx+rv*math.cos(ang), cy+rv*math.sin(ang)]
            if selected:
                c.create_polygon(pts, fill=SELECT_CLR, outline='white', width=3)
            else:
                c.create_polygon(pts, fill=KING_FILL,   outline=KING_OUTLINE, width=2)
            c.create_oval(cx-5,cy-5,cx+5,cy+5, fill=KING_INNER, outline='')

        elif piece==DEFENDER:
            r=CELL//2-m
            shadow_offset=3
            c.create_oval(cx-r+shadow_offset,cy-r+shadow_offset,
                          cx+r+shadow_offset,cy+r+shadow_offset,
                          fill='#0a1a2a', outline='')
            c.create_oval(cx-r,cy-r,cx+r,cy+r,
                          fill=DEF_FILL, outline=DEF_OUTLINE, width=2)
            c.create_line(cx,cy-r+6,cx,cy+r-6, fill='#4a90d9', width=1)
            c.create_line(cx-r+6,cy,cx+r-6,cy, fill='#4a90d9', width=1)

        else: 
            shadow_offset=3
            c.create_rectangle(x1+m+shadow_offset,y1+m+shadow_offset,
                                x2-m+shadow_offset,y2-m+shadow_offset,
                                fill='#1a0505', outline='')
            c.create_rectangle(x1+m,y1+m,x2-m,y2-m,
                                fill=ATK_FILL, outline=ATK_OUTLINE, width=2)

            inner=m+6
            c.create_line(x1+inner,y1+inner,x2-inner,y2-inner,fill='#e87060',width=1)
            c.create_line(x1+inner,y2-inner,x2-inner,y1+inner,fill='#e87060',width=1)

    def _update_hud(self):
        is_my_turn  = (self.cur_turn == self.human_side)
        side_name   = 'ATTACKER' if self.cur_turn==ATTACKER else 'DEFENDER'
        icon        = '⚔' if self.cur_turn==ATTACKER else '🛡'
        sub_txt     = '← Your turn' if is_my_turn else 'Computer thinking…'
        color       = ATK_FILL if self.cur_turn==ATTACKER else DEF_FILL

        self.turn_icon.config(text=icon, fg=color)
        self.turn_label.config(text=f'{side_name}\'S TURN', fg=color)
        self.turn_sub.config(text=sub_txt,
                             fg='#40e0a0' if is_my_turn else '#e0a040')

        a=self.board.count(ATTACKER)
        d=self.board.count(DEFENDER)
        self.atk_count.config(text=str(a))
        self.def_count.config(text=f'{d}+K' if KING in self.board else f'{d} (K lost)')

        kr,kc=find_king(self.board)
        self.king_pos_lbl.config(text=f'Row {kr}, Col {kc}' if kr is not None else 'Captured!')

        self.move_lbl.config(text=f'Move {self.move_count}')

    def _on_click(self, event):
        if self.game_over or self.thinking: return
        if self.cur_turn != self.human_side: return

        col=(event.x-PAD)//CELL; row=(event.y-PAD)//CELL
        if not(0<=row<SIZE and 0<=col<SIZE): return

        if self.selected:
            if (row,col) in self.targets:
                self._human_move(self.selected[0],self.selected[1],row,col)
                return
            self.selected=None; self.targets=[]

        p=self.board[rc(row,col)]
        if p==EMPTY: self._draw_board(); return
        owner=ATTACKER if p==ATTACKER else DEFENDER
        if owner!=self.human_side:
            self.status_lbl.config(text="That's not your piece!")
            self._draw_board(); return
        self.status_lbl.config(text='')
        self.selected=(row,col)
        self.targets=[(r2,c2) for r1,c1,r2,c2 in
                      generate_moves(self.board,self.human_side)
                      if r1==row and c1==col]
        if not self.targets:
            self.status_lbl.config(text='No legal moves for this piece.')
            self.selected=None
        self._draw_board()

    def _human_move(self,r1,c1,r2,c2):
        self.board=apply_move(self.board,r1,c1,r2,c2)
        self.move_count+=1
        piece_name={ATTACKER:'Attacker',DEFENDER:'Defender',KING:'King'}
        self.last_move_lbl.config(text=f'({r1},{c1}) → ({r2},{c2})')
        self.selected=None; self.targets=[]
        self.status_lbl.config(text='')
        self._draw_board()
        w=check_win(self.board)
        if w: self._end_game(w); return
        # switch turn → computer
        self.cur_turn=self.comp_side
        self._update_hud()
        self.after(300, self._computer_turn)

    def _computer_turn(self):
        if self.game_over: return
        self.thinking=True
        self.status_lbl.config(text='Calculating…')
        self._update_hud()
        def run():
            m=best_move_ai(self.board,self.comp_side,self.depth)
            self.after(0, lambda: self._apply_computer_move(m))
        threading.Thread(target=run, daemon=True).start()

    def _apply_computer_move(self,m):
        self.thinking=False
        if self.game_over: return
        if m is None:
            winner=ATTACKER if self.comp_side==DEFENDER else DEFENDER
            self._end_game(winner); return
        r1,c1,r2,c2=m
        self.board=apply_move(self.board,r1,c1,r2,c2)
        self.move_count+=1
        self.last_move_lbl.config(text=f'CPU: ({r1},{c1}) → ({r2},{c2})')
        self.status_lbl.config(text='')
        self._draw_board()
        w=check_win(self.board)
        if w: self._end_game(w); return
        self.cur_turn=self.human_side
        self._update_hud()

    def _end_game(self,winner):
        self.game_over=True
        self._draw_board()
        if winner==DEFENDER:
            title='DEFENDERS WIN!'
            msg='The King has escaped to a corner!'
            color='#40e0a0'
            icon='★'
        else:
            title='ATTACKERS WIN!'
            msg='The King has been captured!'
            color=ATK_FILL
            icon='⚔'
        self.turn_icon.config(text=icon, fg=color)
        self.turn_label.config(text=title, fg=color)
        self.turn_sub.config(text=msg, fg=TEXT_DIM)
        self.status_lbl.config(text='Game over!\nPress Menu to play again.', fg=color)
        self._draw_win_overlay(title, msg, color)

    def _draw_win_overlay(self, title, msg, color):
        c=self.canvas
        # semi-transparent overlay via stipple
        c.create_rectangle(PAD,PAD,PAD+SIZE*CELL,PAD+SIZE*CELL,
                           fill='#000000', outline='', stipple='gray50')
        cx=PAD+SIZE*CELL//2; cy=PAD+SIZE*CELL//2
        c.create_rectangle(cx-160,cy-70,cx+160,cy+70,
                           fill='#0f0b06', outline=color, width=3)
        c.create_text(cx, cy-30, text=title,
                      font=('Georgia',20,'bold'), fill=color)
        c.create_text(cx, cy+10, text=msg,
                      font=('Georgia',11,'italic'), fill=TEXT_WHITE)
        c.create_text(cx, cy+42, text='← Menu to play again',
                      font=('Georgia',9), fill=TEXT_DIM)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Hnefatafl — Viking King\'s Table')
        self.configure(bg=BG)
        self.resizable(True, True)
        self._current = None
        self._show_setup()

    def _set_geometry(self, w, h):
        """Centre window on screen at the given size."""
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x  = max(0, (sw - w) // 2)
        y  = max(0, (sh - h) // 2)
        self.geometry(f'{w}x{h}+{x}+{y}')
        self.minsize(w, h)

    def _show_setup(self):
        if self._current:
            self._current.destroy()
        frame = SetupScreen(self, on_start=self._start_game)
        frame.pack(fill='both', expand=True)
        self._current = frame
        # Use after() so tkinter finishes rendering before we measure
        self.after(50, lambda: (
            self.update_idletasks(),
            self._set_geometry(
                max(480, self.winfo_reqwidth()),
                max(500, self.winfo_reqheight())
            )
        ))

    def _start_game(self, human_side, difficulty):
        if self._current:
            self._current.destroy()
        frame = GameScreen(self, human_side, difficulty, on_menu=self._show_setup)
        frame.pack(fill='both', expand=True)
        self._current = frame
        self.after(50, lambda: (
            self.update_idletasks(),
            self._set_geometry(
                max(820, self.winfo_reqwidth()),
                max(680, self.winfo_reqheight())
            )
        ))


if __name__ == '__main__':
    app = App()
    app.mainloop()