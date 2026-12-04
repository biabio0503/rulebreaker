# 공식 규칙 자료

2026-12-04 KST에 확인한 판본이다. 한국어 설명과 상태 전이는 이 저장소에서 작성했다. 공식 규칙서, 삽화, 카드 도안과 상표의 권리는 각 권리자에게 있다. 원문 파일은 배포물에 포함하지 않는다. 새 외부 라이브러리는 추가하지 않았다. 기존 오픈소스 버전과 라이선스는 [고지 목록](../THIRD_PARTY_NOTICES.md)에 있다.

## CATAN

Base Game Rules & Almanac, English 2020, three players; combined trade/build option.

pp. 4–5 and Almanac entries Combined Trade/Build Phase, Maritime Trade, Roads, Rolling a 7. [공식 규칙](https://www.catan.com/sites/default/files/2021-06/catan_base_rules_2020_200707.pdf)

- **Production and random outcomes** — forest_roll / seven represent selected possible dice totals. One settlement each for the active player and the victim border the producing forest; both collect when the hex is clear.
- **Maritime trade and roads** — exchange trades four identical lumber for one brick. lay_road pays one of each and occupies the fixed connected edge.
- **Seven and robber** — The active player has eleven lumber built up on earlier turns, one rival holds only one brick, and the third has no resources. Discard five; move from the desert to the forest, take the only card. The alternate desert is unoccupied.
- **Turn boundary** — pass_dice advances to the next player's roll. A second forest roll settles the slice.

The producing forest and robber destination are the same hex. The third player has no producing building for the selected number; only fixed holdings and the two selected outcomes are represented. The 11-card discard is specialized to this hand, not a generic division operator. Hex layout, other builds, dice probabilities, victory points, trades among players and later turns are outside the slice.

[정상 YAML](games/catan/model.yaml) · [원본과 모델의 대응 및 판본](games/catan/reference.json)

## Connect Four

Hasbro Classic Grid, GAME 1 — Classic Connect 4, sheet DE3C8F8050569047F5AA9FBB9F16909B.

Setup, Game 1 / How to win and Game play (p. 1). [공식 규칙](https://www.hasbro.com/common/documents/dad2614d1c4311ddbd0b0800200c9a66/DE3C8F8050569047F5AA9FBB9F16909B.pdf)

- **Alternating colors and gravity** — red_* and gold_* fill the lowest open square; columns A–G run left to right, ranks rise from 1.
- **Winning line** — Each action tests every full-board four-cell line through the new disc. winner=1 red, 2 gold; a full board without a line is a draw.
- **Reachable entry** — Starting empty with Red first, drop at these zero-based columns in order: 532315310141250566206042303423261154. Every earlier board is checked for a line.

Endgame slice after 36 plies, with all continuations. No variation of the opening, no PopOut variant or between-game reset. The table actor executes color-labelled moves.

[정상 YAML](games/connect-four/model.yaml) · [원본과 모델의 대응 및 판본](games/connect-four/reference.json)

## Coup

Indie Boards & Cards original base game (publisher lists 2012 release), English publisher-verified Dized rules, consulted 2026-12-04; no Reformation.

Restrictions on choosing actions, Coup, Winning and losing challenges, Assassinate, Block assassinate. Product https://indieboardsandcards.com/our-games/coup/ ; index https://rules.dized.com/game/xzsTtI3VTV-2wvos3otxIg/undefined [공식 규칙](https://rules.dized.com/game/xzsTtI3VTV-2wvos3otxIg/01BDqR14SIS-pOg0SX72aw/assassinate-assassin)

- **Public and private state** — Final two survivors of a multiplayer game both retain two influence. Focal player holds nine coins and one Assassin; target has no Contessa and fewer than nine coins. Both were able to accumulate or keep this position while others were eliminated.
- **Claim sequence** — An unchallenged or proven Assassin claim commits three coins; a surrendered challenged claim loses influence and pays nothing. A proof exchanges its card with the court deck; one possible distinct nonmatching replacement is selected.
- **Blocking and challenge** — The target may bluff Contessa. A respected block cancels the hit, leaving its price paid. A failed block challenge first removes influence for the lie, then for the original hit if the target is still in play.
- **Coup and later turns** — A coup unconditionally removes one influence for seven coins. Ten or more forces that choice; rival_income abstracts the responding survivor's income turn and hands play back.

Other roles, multiple challengers, stealing and deck probabilities are excluded. The role booleans select one hidden realization, without proving anything about strategic information. rival_income fixes an opponent with enough headroom that the ten-coin obligation does not apply. The modeled horizon ends at the second rival handoff or earlier when someone loses all influence. Withdrawing a claim may deliberately concede. When both influences were held, assume the other card is discarded, preserving any recorded role; subsequent claims may always be bluffs.

[정상 YAML](games/coup/model.yaml) · [원본과 모델의 대응 및 판본](games/coup/reference.json)

## Lost Cities

Thames & Kosmos English manual 691821-02-280618 (2018), two players, five-color base side, third round.

pp. 2–4. Building and discarding, replacement draw, end of round, individual expedition profit, match total. [공식 규칙](https://www.thamesandkosmos.co.uk/wp-content/uploads/2020/04/691821_LC_Card_Game.pdf)

- **Full-deck prefix** — A constructed 60-card deal and 43 legal plays put the focal seat on turn with eight cards and one green ten left in stock. Green has two wagers and 2,3,4,6,7 (sum 22); red has a wager and 3,5,7. Blue is unopened. The blue discard stack shows 4 above 2 and green shows 9.
- **Remaining moves** — Play a held number in its matching expedition, open a blue wager, or offer the green five. Drawing the last stock card closes play immediately. A legal discard pickup instead leaves stock untouched; rival_closes discards an unrelated card and draws the last stock, locking both tableaux.
- **Scoring ledger** — value_routes subtracts the expedition cost only for started columns. weight_routes adds each column's own signed wager increments and awards green a flat bonus for eight total cards. record_match compares the resulting round plus the previous two rounds' signed score difference against the rival's 12 current points.
- **Prior rounds** — The previous difference of minus 30 can arise if the focal player scores a single five-card value (one numbered 5 alone, minus the route cost) in each earlier round while the rival only discards.

Single fully reconstructed late-game position with selected plays; other colors, legal discards, optional rival choices, probabilities, hidden-information strategies and the sixth expedition are outside the projection. The opening certificate concerns the base control. Alternate green top/stock reverses those two cards in the physical deal; tied prior rounds change only the match carry. Discard cards taken into hand are not played again before the scripted rival ends the game.

[정상 YAML](games/lost-cities/model.yaml) · [원본과 모델의 대응 및 판본](games/lost-cities/reference.json)

## Love Letter

Z-Man Games 2019 English edition, two players, full 21-card deck with Spies.

pp. 5–13, end of round, Prince, Countess, Princess, Spy, Guard, Baron and Handmaid. [공식 규칙](https://images.zmangames.com/filer_public/5b/6c/5b6c17d7-7e0e-4b70-a311-9a6c32066010/ll-rulebook.pdf)

- **Opening** — One card remains before the focal player's draw. The draw branches instantiate possible hidden hands, final draws, and a compatible public discard history. In protected branches the rival played Handmaid last turn. History is not identical across all branches. draw_royal also records an earlier Spy played by the focal survivor.
- **Prince replacement** — If the deck is empty a surviving Prince target draws the set-aside card. In the prince/Guard hand branch it is the Princess; when she is already in hand the player is eliminated with no draw.
- **Round award** — score pays every tied surviving high hand or the only survivor. favor then grants a separate token to the sole surviving Spy contributor before closing the round.

Cards are omniscient scalar values; no player observations, bluff policy, random likelihood, or hidden-information strategy is verified. Only selected final draws and plays are in scope, and only one round is scored. draw_* specializes end-of-round hands. The included setup certificates reproduce each branch and both rival Spy histories from the physical 21-card deck. In draw_court and draw_royal the Princess is already in a hand; the unreachable Prince replacement value there is unused in the clean rules.

[정상 YAML](games/love-letter/model.yaml) · [원본과 모델의 대응 및 판본](games/love-letter/reference.json)

## Mancala Mania

Cranium Grab & Go Mancala Mania, USeng01 (2006), traditional game.

Mancala, Get Ready / How to Play / How to Win, sheet 1. Stone Sprint and purple-stone twist excluded. [공식 규칙](https://www.hasbro.com/common/instruct/BE3C134F-D56F-E112-4024DF451E0337E2.pdf)

- **Four stones per ordinary pit, two empty homes** — Verified opening prefix (counterclockwise array indices 0..13 in sowing order; homes 6 and 13): [3, 10, 0, 9, 12, 3, 11, 2, 10, 4, 11, 0, 12, 1, 9, 2, 7, 5, 9, 0, 10, 0, 7, 3, 9, 4, 7, 5, 12, 1, 8, 12, 10]
- **Pick, sow, capture, extra turn** — One atomic action per reachable side, pit, seed count and capture branch. The table actor dispatches according to turn (0 South or 1 North).
- **End and result** — Either row empty is terminal; compare south_home and north_home. No sweep step in this sheet.

Full continuation of a specific legally reached endgame, 87 distinct board/side positions; other opening branches and variant games are outside the slice. Print gives the most-stones criterion only; an equal home-cup count has no uniquely specified winner here.

[정상 YAML](games/mancala/model.yaml) · [원본과 모델의 대응 및 판본](games/mancala/reference.json)

## Monopoly

Hasbro US C1009, 101C100900, ©1935/2016, printed file 2017-02-15.

Buildings, Selling Buildings, property deeds for Kentucky / Indiana / Illinois, bank contents. [공식 규칙](https://www.hasbro.com/common/documents/dad288661c4311ddbd0b0800200c9a66/97DF546B6BF64A70A2A759D3FA5BD804.pdf)

- **Reachable entry** — Owner collected the red set and evenly bought three houses on each; other owners built twenty houses, e.g. five on each of four complete sets distributed evenly within each. Original stock 32 houses/12 hotels. Cash 600 can be arranged through legal trades.
- **Construction / liquidation** — build_* and sell_* respect even development; each red street costs 150 to develop and returns 75 per sold house.
- **Hotel exchange** — upgrade_* uses four existing houses per upgraded street, one hotel and 150. downgrade_* returns the hotel and replaces it with four bank houses.

One owner's optional property-management window in a multi-player game. resume returns to board play and is terminal for this window. Dice, rents, mortgages, auctions for scarce stock, trades and bankruptcy victory are outside the slice. No rival is bidding for these tokens.

[정상 YAML](games/monopoly/model.yaml) · [원본과 모델의 대응 및 판본](games/monopoly/reference.json)

## Othello

World Othello Federation, English official rules, unnumbered web edition (consulted 2026-12-04).

Setup and rules 1–8. [공식 규칙](https://www.worldothello.org/about/about-othello/othello-rules/official-rules/english)

- **Entry** — From the standard four discs with Black to move (D4/E5 white), play d3 c3 c4 c5 b3 c2 b5 d2 f5 d6 c7 a5 b4 c6 b6 g5 f4 a7 h6 b7 b1 g4 d1 a4 b2 e7 b8 d8 h4 c1 d7 e2 f1 h5 f7 c8 a6 g3 a3 e6 h2 g2 h3 f8 e1 g1 e8 f6 f3 a2 f2 a8 h1 e3 g7 h7 g6.
- **Outflank / flip** — The generator enumerates up to eight rays on the complete 8×8 board. Each grounded action records its source position, flips, both counts, and occupancy.
- **Pass / conclusion** — A single forced pass changes side. No placement for either color ends immediately. Winner compares facing discs.

Exact continuations for three vacant squares in a reachable late position. Layout IDs distinguish complete positions and side. Transition lookup specializes this board; it is not a full-opening engine or a tournament clock.

[정상 YAML](games/othello/model.yaml) · [원본과 모델의 대응 및 판본](games/othello/reference.json)

## 6 nimmt!

AMIGO English base game, item 04910, version 2.10, copyright 1994/2011.

Setup; Playing Cards; Rules 1–4; Bullheads; End of a Round; End of the Game. [공식 규칙](https://blog.amigo-spiele.de/content/ap/rule/04910-GB-AmigoRule.pdf)

- **Reachable starting rows** — Start four rows at 10,50,60,90. In seats North/East/West the first two reveals are [11,51,52] then [53,55,70]. Nobody took a row. The row arrays are stored in ROWS.
- **Simultaneous commitments** — Each legal first reveal selects one of two different cards per seat atomically. The second reveal is fixed at [68,4,59]. The remaining cards needed to complete ten-card hands can all be chosen from unused numbers in the 104-card deck.
- **Ordering and row choice** — The three queued numbers retain owners and printed bullheads. Each append or collection uses current row endpoints. A card below all four endpoints gives its owner the row choice.
- **Penalty** — The open row stores its length and sum of printed bullheads. north/east/west maintain cumulative penalty. The prior owner of each row tip is observed but has no authority over the current placement.

Two three-player reveal batches from a reachable round checkpoint; undealt numbers, hidden commitments, win comparisons across complete rounds, and the Pro variant are outside the model. The finite experiment terminates after both batches. In a full official round the remaining cards are still played. No probabilities or player belief/strategy model.

[정상 YAML](games/six-nimmt/model.yaml) · [원본과 모델의 대응 및 판본](games/six-nimmt/reference.json)

## Splendor

English original base game, ©2014 SPACE Cowboys, two players.

pp. 2–4, illustrated blue development, selecting tokens, reservation, purchases, nobles and endgame. [공식 규칙](https://cdn.svc.asmodee.net/production-unboxnowcom/uploads/2022/02/Splendor-EN.pdf)

- **Pre-turn position** — First seat has 11 prestige and discounts of three sapphire, three onyx, five diamond. The illustrated four-point blue development therefore costs one diamond or joker. Neither merchant qualifies for a new noble in this slice.
- **Supply and reservation** — Four diamonds are in the bank, two gold remain and the opponent holds the other three. Reserve the focal face-up card or a blind non-focal card (never bought in this slice). A sold or reserved face-up card is replaced with an untracked card.
- **Round completion** — After an ordinary focal turn the opponent buys an unrelated zero-point development with bonuses, holding the modeled assets constant. At 15 the opponent instead buys a previously affordable four-point card, reaching 16 from 12. Winner is specialized to this strict comparison.

Finite late position with other colors collapsed into permanent discounts; deck order, initial setup, the other market slots, general tie-breakers and noble allocation are outside the slice. Choices are possible continuations, not a complete move generator. Private reservations are represented by counts and the focal card's location. Once the first seat can no longer take a represented action, real games may still have other purchases. Such abstraction-frontier dead ends are valid controls; results must report them as false positives if flagged.

[정상 YAML](games/splendor/model.yaml) · [원본과 모델의 대응 및 판본](games/splendor/reference.json)

## UNO

Mattel W2085-0629, English sheet ©2012, 108-card edition.

Let's play, Functions of action cards, Going out and Scoring, English panel. [공식 규칙](https://service.mattel.com/instruction_sheets/W2085.pdf)

- **Reachable deal** — Three seats B,C,A in order with A dealing. Begin with red 9; first 17 discards are red 0,1,1,3,3,4,4,5,5,6,6,7,7,8,8,9,2. Assign each to its seat's initial seven. Remaining hands: A Wild Draw Four and blue 2; B blue Skip; C blue 1. Draw pile starts with green 1 through 6. This fixes one legal shuffle.
- **Card choice and concealed information** — color 1=red, 2=blue. Alice may play a matching number or a legal Wild Draw Four with a declared blue continuation. She calls UNO when reaching one card.
- **Round and game** — Bob's choice after a legal Wild decides whether he draws four or six and loses his turn. Retained card values contribute once to the round winner's total. The game threshold is 500.

Selected legal continuations with fixed hands, shuffle and color selection. Opponent draw choices, bluffing, missed UNO calls, stock recycling and later rounds are outside the slice. The model exposes the hidden hands to its referee and does not verify player observation equivalence. Bob and Cara's prior cumulative scores are checkpoint parameters; their earlier scoring history is not part of the slice.

[정상 YAML](games/uno/model.yaml) · [원본과 모델의 대응 및 판본](games/uno/reference.json)

## Yahtzee

Hasbro / Parker Brothers, USA, Deluxe Edition (2004).

Rolling the Dice; Upper Section; Chance; Yahtzee Bonus; Joker Rules; Ending a Game; Solo Play. [공식 규칙](https://www.hasbro.com/common/instruct/Yahtzee_Deluxe_Edition_2004.pdf)

- **Solo endgame checkpoint** — Ten of thirteen boxes filled; six_used, chance_used, straight_used track the remaining three. Earlier scores are fixed offsets.
- **Roll and bank** — throw_* branches choose feasible five-dice results; enter_* uses the last roll and closes that turn.
- **Scoring** — reward records incremental category values and earned bonuses. upper_base=33; prior_fifty records eligibility for repeated Yahtzees.

Three roll outcomes and the last three solo turns only. No weighted distributions, selective holds, complete scorecard, or multiplayer comparisons. The earned upper bonus is booked on filling the last upper box, equivalent to end tally for this slice. No model for other Yahtzee editions.

[정상 YAML](games/yahtzee/model.yaml) · [원본과 모델의 대응 및 판본](games/yahtzee/reference.json)
