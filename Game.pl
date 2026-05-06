board_size(9).
%convert (Row,Col) to flat list index and back
rc_to_index(Row, Col, Index):-
    board_size(Size), Index is Row * Size + Col.
index_to_rc(Index, Row, Col):-
    board_size(Size), Row is Index // Size, Col is Index mod Size.

%check if a position is inside the 9x9 board
inBounds(Row, Col):-
    board_size(Size), Max is Size - 1,
    Row >= 0, Row =< Max, Col >= 0, Col =< Max.

%special squares
isCorner(0,0). isCorner(0,8). isCorner(8,0). isCorner(8,8).
isThrone(4,4).

%read the piece at (Row,Col)
getCell(Board, Row, Col, Piece):-
    inBounds(Row, Col),
    rc_to_index(Row, Col, Index),
    myNth0(Index, Board, Piece).

%return a new board with one cell changed
setCell(Board, Row, Col, NewPiece, NewBoard):-
    inBounds(Row, Col),
    rc_to_index(Row, Col, Index),
    replace_nth0(Board, Index, NewPiece, NewBoard).
%base case if index=0,replace the H
replace_nth0([_|T], 0, New, [New|T]).
%recursive case,keep the H and recurse the T,decrease i by 1
replace_nth0([H|T], I, New, [H|T2]):-
    I > 0, I1 is I-1, replace_nth0(T, I1, New, T2).
%get element at index N
myNth0(0, [H|_], H). %base case N=0,return H
myNth0(N, [_|T], X):-%recursive case, decrease N and move to tail
    N > 0,
    N1 is N - 1,
    myNth0(N1, T, X).

%filter a list
myInclude(_, [], []).%if list is empty return empty list
myInclude(Pred, [H|T], [H|R]):-
    call(Pred, H),%tests if H satisfies the condition, if it does we keep the H in result list
    myInclude(Pred, T, R).%recurse on T
myInclude(Pred, [_|T], R):-%if H doesnt satisfy the condition its skipped
    myInclude(Pred, T, R).

%base case: if only 1 element then its the min
myMinList([H], H).
%compare H with the min in tail
myMinList([H|T], Min):-
    myMinList(T, MinT),
    Min is min(H, MinT).

initial_board(Board):-
    R0 = [empty,empty,empty,attacker,attacker,attacker,empty,empty,empty],
    R1 = [empty,empty,empty,empty,attacker,empty,empty,empty,empty],
    R2 = [empty,empty,empty,empty,defender,empty,empty,empty,empty],
    R3 = [attacker,empty,empty,empty,defender,empty,empty,empty,attacker],
    R4 = [attacker,attacker,defender,defender,king,defender,defender,attacker,attacker],
    R5 = [attacker,empty,empty,empty,defender,empty,empty,empty,attacker],
    R6 = [empty,empty,empty,empty,defender,empty,empty,empty,empty],
    R7 = [empty,empty,empty,empty,attacker,empty,empty,empty,empty],
    R8 = [empty,empty,empty,attacker,attacker,attacker,empty,empty,empty],
    append([R0,R1,R2,R3,R4,R5,R6,R7,R8], Board).%used to merge all into 1 flat list

%physically move a piece (no captures, no win check)
applyMove(Board, FR, FC, TR, TC, NewBoard):-%read the piece r,c
    getCell(Board, FR, FC, Piece), 
    Piece \= empty,%checks if its not empty
    setCell(Board, FR, FC, empty, Board1), %clears the sources cell
    setCell(Board1, TR, TC, Piece, NewBoard).%applies the move to destination cell

% print the board to the terminal
printBoard(Board) :-
    nl,
    write('    '),
    printColHeaders(0), nl,
    write('    '),
    printSeparator(0), nl,
    printRows(Board, 0),
    nl.

printColHeaders(9) :- !.
printColHeaders(C) :-
    format("  ~w ", [C]),
    C1 is C + 1,
    printColHeaders(C1).

printSeparator(9) :- !.
printSeparator(C) :-
    write('-------'),
    C1 is C + 1,
    printSeparator(C1).

printRows(_, 9) :- !.
printRows(Board, Row) :-
    format(" ~w | ", [Row]),
    printRowcells(Board, Row, 0), nl,
    Next is Row + 1,
    printRows(Board, Next).

printRowcells(_, _, 9) :- !.
printRowcells(Board, Row, Col) :-
    getCell(Board, Row, Col, Piece),%reads the cell
    piece_symbol(Row, Col, Piece, Sym),%find its symbol
    format(" ~w  ", [Sym]),
    Next is Col + 1, %move to the next column
    printRowcells(Board, Row, Next).

piece_symbol(Row, Col, empty,    'X') :- isCorner(Row, Col), !.
piece_symbol(4,   4,   empty,    'T') :- !.
piece_symbol(_,   _,   empty,    '.') :- !.
piece_symbol(_,   _,   attacker, 'A') :- !.
piece_symbol(_,   _,   defender, 'D') :- !.
piece_symbol(_,   _,   king,     'K') :- !.

%find where the king currently is
findKing(Board, Row, Col):-
    findKingIndex(Board, 0, Index), %reads the list until kings index is found
    index_to_rc(Index, Row, Col), %convert to (r,c)
    !.
findKingIndex([king|_], Index, Index).%if king is the H
findKingIndex([_|T], Acc, Index):- %recursive reading the list
    Acc1 is Acc + 1,
    findKingIndex(T, Acc1, Index).

%count pieces on the board
%uses myInclude to filter the board list keeping only elements matching Type
count_pieces(Board, Type, N):-
    myInclude(=(Type), Board, L), length(L, N).%counts its length
count_attackers(Board, N):-
    count_pieces(Board, attacker, N).
count_defenders(Board, N):-
    count_pieces(Board, defender, D),
    count_pieces(Board, king, K), N is D+K.
%define the relationship between pieces
opponent(attacker,defender). 
opponent(attacker,king).
opponent(defender,attacker). 
opponent(king,attacker).
sameSide(attacker,attacker).
sameSide(defender,defender).
sameSide(defender,king).
sameSide(king,defender). 
sameSide(king,king).

%a move is valid if source has a piece, it's a straight line, path is clear, destination is empty
validmove(Board, Row1, Col1, Row2, Col2):-
    sourcehaspiece(Board, Row1, Col1),
    getCell(Board, Row1, Col1, Piece),
    (   isCorner(Row2,Col2) ->  Piece =  king; true),
    (   isThrone(Row2,Col2) ->  Piece =  king; true),
    straightmove(Row1, Col1, Row2, Col2),
    ispathclear(Board, Row1, Col1, Row2, Col2),
    iscellempty(Board, Row2, Col2).

straightmove(Row1, Col1, Row2, Col2):-
    (Row1 =:= Row2 ; Col1 =:= Col2), %same row or same column
    (Row1 =\= Row2 ; Col1 =\= Col2). %not the same cell

ispathclear(Board, Row, Col1, Row, Col2):- %horizontal move left to right
    Col1 < Col2,
    Next is Col1+1,
    checkifhorizontal(Board, Row, Next, Col2).
ispathclear(Board, Row, Col1, Row, Col2):- %horizontal move right to left
    Col1 > Col2,
    Next is Col2+1,
    checkifhorizontal(Board, Row, Next, Col1).
ispathclear(Board, Row1, Col, Row2, Col):- %vertical move top to bottom
    Row1 < Row2,
    Next is Row1+1,
    checkifvertical(Board, Next, Row2, Col).
ispathclear(Board, Row1, Col, Row2, Col):- %vertical move bottom to top
    Row1 > Row2,
    Next is Row2+1,
    checkifvertical(Board, Next, Row1, Col).

checkifhorizontal(_, _, Col, End):-
    Col >= End.
checkifhorizontal(Board, Row, Col, End):- %checker for each cell if it's empty
    iscellempty(Board, Row, Col),
    Next is Col+1,
    checkifhorizontal(Board, Row, Next, End).
checkifvertical(_, Row, End, _):-
    Row >= End.
checkifvertical(Board, Row, End, Col):-
    iscellempty(Board, Row, Col),
    Next is Row+1,
    checkifvertical(Board, Next, End, Col).

sourcehaspiece(Board, R, C):-
    getCell(Board, R, C, X),
    X \= empty.
iscellempty(Board, R, C):-
    getCell(Board, R, C, empty).

%check and apply captures in each direction after a move
captureRight(Board, Row, Col, NewBoard):-
    C1 is Col+1,
    C2 is Col+2,
    getCell(Board, Row, Col, P1),
    getCell(Board, Row, C1, P2),
    getCell(Board, Row, C2, P3),
    opponent(P1, P2),
    sameSide(P1, P3),
    setCell(Board, Row, C1, empty, NewBoard).
captureLeft(Board, Row, Col, NewBoard):-
    C1 is Col-1,
    C2 is Col-2,
    getCell(Board, Row, Col, P1),
    getCell(Board, Row, C1, P2),
    getCell(Board, Row, C2, P3),
    opponent(P1, P2),
    sameSide(P1, P3),
    setCell(Board, Row, C1, empty, NewBoard).
captureUp(Board, Row, Col, NewBoard):-
    R1 is Row-1,
    R2 is Row-2,
    getCell(Board, Row, Col, P1),
    getCell(Board, R1, Col, P2),
    getCell(Board, R2, Col, P3),
    opponent(P1, P2),
    sameSide(P1, P3),
    setCell(Board, R1, Col, empty, NewBoard).
captureDown(Board, Row, Col, NewBoard):-
    R1 is Row+1,
    R2 is Row+2,
    getCell(Board, Row, Col, P1),
    getCell(Board, R1, Col, P2),
    getCell(Board, R2, Col, P3),
    opponent(P1, P2), sameSide(P1, P3),
    setCell(Board, R1, Col, empty, NewBoard).

pieceOwner(attacker, attacker).
pieceOwner(defender, defender).
pieceOwner(king, defender).   %king belongs to the defender side

difficultyDepth(easy,1).
difficultyDepth(medium,3).
difficultyDepth(hard,5).

startGame:-
    write('Choose Game Mode: (Easy - Medium - Hard): '), 
    read(D),
    difficultyDepth(D, Depth),
    write('Play as: (Attacker - Defender): '),
    read(Human),
    ( Human=attacker -> Comp=defender ; Comp=attacker ),
    initial_board(Board),
    gameLoop(Board, attacker, Human, Comp, Depth).   %attackers always go first

%game looping: prints board, checks for winner, routes to human or computer
gameLoop(Board, Cur, Human, Comp, Depth):-
    printBoard(Board),
    ( checkWin(Board, Winner) -> declareWinner(Winner)
    ; Cur = Human ->
        humanTurn(Board, Human, NB),
        switchTurn(Cur, Next),
        gameLoop(NB, Next, Human, Comp, Depth)
    ;
        computerTurn(Board, Comp, Depth, NB),
        switchTurn(Cur, Next), 
    gameLoop(NB, Next, Human, Comp, Depth)
    ).

switchTurn(attacker, defender). switchTurn(defender, attacker).

%human: reads move, validates it, applies it
humanTurn(Board, Player, NewBoard):-
    format('[~w] Enter move - Row1. Col1. Row2. Col2.~n', [Player]),
    read(R1), read(C1), read(R2), read(C2),
    ( getCell(Board,R1,C1,P), pieceOwner(P,Player),   %piece must belong to this player
      validmove(Board,R1,C1,R2,C2) ->                  %move must be legal
        applyMove(Board,R1,C1,R2,C2, B1),
        applyCaptures(B1, R2,C2, NewBoard)
    ;
        write('Invalid move, try again.'), 
    nl,
        humanTurn(Board, Player, NewBoard)
    ).

%computer: uses alpha-beta to pick and play best move
computerTurn(Board, Player, Depth, NewBoard):-
    write('[Computer thinking...]'), nl,
    bestMove(Board, Player, Depth, Best),
    ( Best=null -> write('No moves available!'),
        nl, NewBoard=Board
    ;
        Best = move(R1,C1,R2,C2),
        format('[Computer] (~w,~w) -> (~w,~w)~n', [R1,C1,R2,C2]),
        applyMove(Board,R1,C1,R2,C2, B1),
        applyCaptures(B1, R2,C2, NewBoard)
    ).

applyCaptures(B0, R,C, BFinal):-
    ( captureRight(B0,R,C,B1)-> true ; B1=B0 ),
    ( captureLeft(B1,R,C,B2)-> true ; B2=B1 ),
    ( captureUp(B2,R,C,B3)-> true ; B3=B2 ),
    ( captureDown(B3,R,C,BFinal)-> true ; BFinal=B3 ).

checkWin(Board, defender):-   %king reached a corner
    findKing(Board, KR, KC),
    isCorner(KR, KC).
checkWin(Board, attacker):-   
    \+ member(king, Board).
checkWin(Board, attacker):-   %king is fully surrounded with no escape
    findKing(Board, KR, KC),
    Up is KR-1,
    Dn is KR+1,
    Lt is KC-1, 
    Rt is KC+1,
    isBlocked(Board,Up,KC),
    isBlocked(Board,Dn,KC),
    isBlocked(Board,KR,Lt),
    isBlocked(Board,KR,Rt).

%a cell blocks the king if out of bounds, attacker, corner, or throne
%out-of-bounds counting as blocked handles wall/corner cases naturally
isBlocked(_,R,_):- 
    (R<0 ; R>8), 
    !.
isBlocked(_,_,C):- 
    (C<0 ; C>8),
    !.
isBlocked(Board,R,C):-
    getCell(Board,R,C,attacker),
    !.
isBlocked(_,R,C):- 
    isCorner(R,C), 
    !.
isBlocked(_,R,C):-
    isThrone(R,C).

declareWinner(defender):- 
    write('Defenders Win, The King escaped!'), nl.
declareWinner(attacker):- 
    write('Attackers Win, The King is caught!'), nl.

%all legal moves for a player
generateMoves(Board, Player, Moves):-
    findall(move(R1,C1,R2,C2),
        ( between(0,8,R1), between(0,8,C1),
          getCell(Board,R1,C1,P), pieceOwner(P,Player),
          between(0,8,R2), between(0,8,C2),
          validmove(Board,R1,C1,R2,C2)
        ), Moves).

%scores the board from the attacker's perspective
%positive= good for attacker, negative = good for defender
evaluate(Board, Score):-
    ( checkWin(Board, attacker) -> Score = 100000
    ; checkWin(Board, defender) -> Score = -100000
    ;
        count_attackers(Board, A),
        count_defenders(Board, D),
        kingDistToCorner(Board, Dist),   %farther king = better for attacker
        kingMobility(Board, Mob),        %fewer king moves = better for attacker
        attackersNearKing(Board, Near),  %more attackers near king = better
        Score is A*10 - D*15 + Dist*8 - Mob*4 + Near*6
    ).

%Manhattan distance from king to nearest corner
kingDistToCorner(Board, Dist):-
    ( findKing(Board, R, C) ->
        D1 is R+C,
        D2 is R+(8-C),
        D3 is (8-R)+C,
        D4 is (8-R)+(8-C),
        myMinList([D1,D2,D3,D4], Dist)
    ; Dist=0 ).

%how many squares the king can legally move to
kingMobility(Board, N):-
    ( findKing(Board, R, C) ->
        findall(1,(between(0,8,R2),between(0,8,C2),validmove(Board,R,C,R2,C2)),L), length(L,N)
    ; N=0 ).

%how many attackers are directly adjacent to the king
attackersNearKing(Board, N):-
    ( findKing(Board, KR, KC) ->
        Up is KR-1, Dn is KR+1, Lt is KC-1, Rt is KC+1,
        findall(1,(member(p(R,C),[p(Up,KC),p(Dn,KC),p(KR,Lt),p(KR,Rt)]),
                  R>=0,R=<8,C>=0,C=<8,getCell(Board,R,C,attacker)),L), length(L,N)
    ; N=0 ).

%attacker maximizes the score, defender minimizes it
bestMove(Board, Player, Depth, BestMove):-
    generateMoves(Board, Player, Moves),
    ( Moves=[] -> BestMove=null
    ;
        switchTurn(Player, Opp), D1 is Depth-1,
        ( Player=attacker ->
            abSearch(max,Board,Moves,Opp,D1,-100000,100000,null,-100000,BestMove,_)
        ;
            abSearch(min,Board,Moves,Opp,D1,-100000,100000,null,100000,BestMove,_)
        )
    ).

%base case: depth limit reached, evaluate the board
alphaBeta(Board, 0, _, _, _, Score):-
    !,
    evaluate(Board, Score).
alphaBeta(Board, Depth, Player, Alpha, Beta, Score) :-
    ( checkWin(Board,_) -> evaluate(Board, Score)   %game already over at this node
    ;
        generateMoves(Board, Player, Moves),
        ( Moves=[] -> evaluate(Board, Score)
        ;
            switchTurn(Player, Opp), D1 is Depth-1,
            ( Player=attacker ->
                abSearch(max,Board,Moves,Opp,D1,Alpha,Beta,null,-100000,_,Score)
            ;
                abSearch(min,Board,Moves,Opp,D1,Alpha,Beta,null,100000,_,Score)
            )
        )
    ).

abSearch(_,_,[],_,_,_,_,BM,BS,BM,BS):- !.   %no moves left, return best found

%maximizing node: attacker picks highest score
abSearch(max, Board,[move(R1,C1,R2,C2)|Rest],Opp,D,Alpha,Beta,CM,CS,BM,BS):-
    applyMove(Board,R1,C1,R2,C2,B1), applyCaptures(B1,R2,C2,B2),
    alphaBeta(B2,D,Opp,Alpha,Beta,Score),
    ( Score>CS -> NM=move(R1,C1,R2,C2), NS=Score ; NM=CM, NS=CS ),
    NA is max(Alpha,NS),
    ( NA>=Beta -> BM=NM, BS=NS   %beta cutoff, prune remaining branches
    ; abSearch(max,Board,Rest,Opp,D,NA,Beta,NM,NS,BM,BS)
    ).

%minimizing node: defender picks lowest score
abSearch(min, Board,[move(R1,C1,R2,C2)|Rest],Opp,D,Alpha,Beta,CM,CS,BM,BS):-
    applyMove(Board,R1,C1,R2,C2,B1), applyCaptures(B1,R2,C2,B2),
    alphaBeta(B2,D,Opp,Alpha,Beta,Score),
    ( Score<CS -> NM=move(R1,C1,R2,C2), NS=Score ; NM=CM, NS=CS ),
    NB is min(Beta,NS),
    ( Alpha>=NB -> BM=NM, BS=NS   %alpha cutoff, prune remaining branches
    ; abSearch(min,Board,Rest,Opp,D,Alpha,NB,NM,NS,BM,BS)
    ).