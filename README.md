# Killer Sudoku pomocí SAT solveru

Projekt do předmětu NAIL062 Výroková a predikátová logika, MFF UK.

Skript `killer_sudoku.py` řeší Killer Sudoku na mřížce $n \times n$ (kde n je čtverec, tedy 4, 9, 16, ...). Načte instanci ze souboru, zakóduje ji do CNF ve formátu DIMACS, zavolá na to SAT solver Glucose a z modelu, který Glucose najde, vypíše vyplněnou mřížku.

## 1. Popis problému

Killer Sudoku je normální sudoku, ke kterému jsou navíc klece se součty.

Vstup:
- velikost mřížky $n = b^2$ pro nějaké přirozené b, bloky mají velikost $b \times b$
- buňky $(r, c)$, kde $r, c \in \lbrace 0, \dots, n-1\rbrace$
- rozdělení buněk na klece $K_1, \dots, K_m$, každá buňka je v právě jedné kleci
- ke každé kleci $K_j$ její součet $s_j$

Řešení je vyplnění každé buňky číslem $g(r, c) \in \lbrace 1, \dots, n\rbrace$ tak, aby:

1. v každém řádku byla čísla různá
2. v každém sloupci byla čísla různá
3. v každém bloku $b \times b$ byla čísla různá
4. v každé kleci byla čísla různá
5. součet čísel v každé kleci $K_j$ byl $s_j$

Body 1-3 jsou normální sudoku, body 4-5 jsou ta "killer" část.

Snažíme se zjistit, jestli existuje takové vyplnění. Pokud ano, skript ho vypíše, pokud ne, vypíše `UNSAT`.

## 2. Kódování do CNF

### Proměnné

Pro každou buňku a každé číslo mám jednu výrokovou proměnnou:

$$p^{v}_{r,c} = \text{"v buňce } (r, c) \text{ je číslo } v\text{"}$$

Celkem je to $n^3$ proměnných (pro 4x4 je to 64, pro 9x9 je to 729).

V DIMACS musí být proměnné čísla od 1, takže je čísluju funkcí `var`:

$$\mathrm{var}(r, c, v) = r \cdot n^2 + c \cdot n + v$$

Funguje to jako počítadlo: nejrychleji se mění v, pak sloupec, pak řádek. Vyjdou čísla 1 až $n^3$.

Dekódování (`decode_var`) je opačný převod. Od čísla proměnné odečtu 1 a pak pomocí celočíselného dělení a zbytku po dělení n dostanu zpátky v, sloupec a řádek. Z modelu od Glucose beru jen kladné proměnné, teda ty, co jsou pravda, a jen čísla 1 až $n^3$ (vyšší čísla jsou pomocné proměnné pro součty, viz dál).

### Buňky

V každé buňce je alespoň jedno číslo - pro každou buňku jedna klauzule:

$$p^{1}_{r,c} \lor p^{2}_{r,c} \lor \dots \lor p^{n}_{r,c}$$

V každé buňce je nejvýše jedno číslo - pro každou buňku a každou dvojici čísel $v_1 < v_2$:

$$\lnot p^{v_1}_{r,c} \lor \lnot p^{v_2}_{r,c}$$

Dohromady to znamená, že v každé buňce je právě jedno číslo.

### Řádky, sloupce, bloky

Pro každý řádek, každé číslo v a každou dvojici buněk v řádku přidám klauzuli "nemají obě číslo v":

$$\lnot p^{v}_{r,c} \lor \lnot p^{v}_{r,c'}$$

Pro sloupce a bloky úplně stejně, jen s jinými skupinami buněk. V kódu to dělá jedna funkce `at_most_once(cells, n)`, které se předá seznam buněk (řádek, sloupec, blok nebo klec).

Klauzule "každé číslo je v řádku alespoň jednou" nepotřebuju. Řádek má n buněk, v každé je jedno číslo a žádné se neopakuje, takže tam musí být všechna.

### Klece

#### Čísla se v kleci neopakují
Stejně jako u řádků, zavolám `at_most_once` na buňky klece.

#### Součet
Tohle nejde zapsat jako "ne obě zároveň". Čísla se v kleci neopakují a u součtu nezáleží na pořadí, takže stačí znát množiny čísel se správným součtem. Třeba klec 2 buněk se součtem 5 ve 4x4 může mít jen $\lbrace 1, 4\rbrace$ nebo $\lbrace 2, 3\rbrace$.

Pro každou klec s q buňkami najdu všechny množiny q různých čísel z 1 až n se správným součtem (funkce `subsets`). Pro každou takovou množinu A přidám novou pomocnou proměnnou $y_A$ = "klec používá množinu A". Pomocné proměnné mají čísla od $n^3 + 1$ dál, aby se nepletly s $p^{v}_{r,c}$.

Pak přidám klauzule:

- když klec používá A, má každá buňka $(r, c)$ klece číslo z A:

$$\lnot y_A \lor p^{v_1}_{r,c} \lor \dots \lor p^{v_q}_{r,c}$$

kde $A = \lbrace v_1, \dots, v_q\rbrace$

- klec používá alespoň jednu z povolených množin $A_1, \dots, A_t$:

$$y_{A_1} \lor y_{A_2} \lor \dots \lor y_{A_t}$$

Tohle nám stačí, protože když klec používá A, mají všechny její buňky čísla z A, a protože se čísla v kleci neopakují a A má stejně prvků jako klec buněk, jsou v kleci přesně čísla z A, takže součet sedí.

Příklad: klec `c` z `small_sat.txt` má buňky (1,0) a (2,0) a součet 5. Povolené množiny jsou $\lbrace 1, 4\rbrace$ a $\lbrace 2, 3\rbrace$, takže vzniknou 2 pomocné proměnné a 5 klauzulí:

$$\lnot y_{\lbrace 1,4\rbrace} \lor p^{1}_{1,0} \lor p^{4}_{1,0} \qquad \lnot y_{\lbrace 1,4\rbrace} \lor p^{1}_{2,0} \lor p^{4}_{2,0}$$

$$\lnot y_{\lbrace 2,3\rbrace} \lor p^{2}_{1,0} \lor p^{3}_{1,0} \qquad \lnot y_{\lbrace 2,3\rbrace} \lor p^{2}_{2,0} \lor p^{3}_{2,0}$$

$$y_{\lbrace 1,4\rbrace} \lor y_{\lbrace 2,3\rbrace}$$

Když klec nemá žádnou povolenou množinu (např. 2 buňky se součtem 20 ve 4x4), přidám novou proměnnou z a klauzule z a $\lnot z$, takže výsledek je rovnou nesplnitelný.

S pomocnými proměnnými už to není stejná formule jako bez nich, ale je splnitelná právě tehdy, když má instance řešení, a pomocné proměnné při dekódování ignoruju.

### Velikost

Pro `small_sat.txt` (4x4) vyjde 75 proměnných (64 + 11 pomocných) a 466 klauzulí:

- buňka alespoň jedno číslo: 16
- buňka nejvýše jedno číslo: 96
- řádky, sloupce, bloky: 3 x 96 = 288
- klece bez opakování: 36
- součty: 30

### Alternativy

#### Původní kódování součtu (zakázané q-tice)

Nejdřív jsem součty kódoval nejjednodušeji: pro klec s q buňkami jsem prošel všechny možné q-tice čísel a každou, která má špatný součet, jsem zakázal jednou klauzulí. Pro buňky $(r_1, c_1), \dots, (r_q, c_q)$ a q-tici $(v_1, \dots, v_q)$ se špatným součtem:

$$\lnot p^{v_1}_{r_1,c_1} \lor \lnot p^{v_2}_{r_2,c_2} \lor \dots \lor \lnot p^{v_q}_{r_q,c_q}$$

To znamená "není pravda, že buňky mají zároveň přesně tahle čísla". Nepotřebuje to žádné pomocné proměnné, ale klec s q buňkami má $n^q$ možných q-tic, takže počet klauzulí roste hrozně rychle (klec 6 buněk ve 9x9 dá $9^6 = 531\,441$ q-tic). Pro `small_sat.txt` to bylo 132 klauzulí na součty místo 30. Kvůli tomu jsem přešel na množiny, viz experimenty. Tahle verze je v historii repa (commit `Add documentation`).

#### Klauzule "alespoň jednou" pro řádky, sloupce a bloky

Nejsou potřeba, ale mohly by solveru pomoct.

## 3. Uživatelská dokumentace

### Instalace Glucose

Potřeba je Python 3 a Glucose 4.2 dostupný v `PATH` jako `glucose`. Na macOS jsem ho kompiloval ze zdrojáků:

```
git clone https://github.com/audemard/glucose.git
cd glucose/simp
make r
ln -s "$(pwd)/glucose_release" ~/.local/bin/glucose
```

(`make rs` pro statickou verzi na macOS nefunguje)

### Spuštění

```
python3 killer_sudoku.py instances/small_sat.txt
```

Přepínače:

- `--print-cnf` - vypíše vygenerovanou CNF ve formátu DIMACS
- `--stats` - vypíše výstup Glucose (statistiky), kromě řádku s modelem
- `-h` - nápověda

CNF se ukládá do `formula.cnf` v aktuální složce.

### Formát vstupu

```
4
a a b b
c d d e
c f g e
h f g g
a=3 b=7 c=5 d=5 e=5 f=4 g=7 h=4
```

- první řádek je n
- pak n řádků mřížky, u každé buňky název klece, do které patří, oddělené mezerou
- poslední řádek jsou součty klecí `název=součet`

Názvy klecí můžou být delší (`aa`, `ab`, ...), takže to funguje i pro velké mřížky.

### Výstup

Vyplněná mřížka s čarami mezi bloky:

```
1 2 | 3 4
3 4 | 1 2
----+----
2 1 | 4 3
4 3 | 2 1
```

Pokud řešení neexistuje, vypíše se `UNSAT`.

### Generátor instancí

```
python3 generate.py 9 instances/medium_9x9.txt --min-cage 2 --max-cage 4 --seed 1
```

Argumenty: velikost mřížky, výstupní soubor, rozsah velikosti klecí a seed (se stejným seedem vyjde stejná instance).

Generátor vyrobí platné vyplněné sudoku podle vzorce, zamíchá ho (přejmenuje čísla, přehází řádky a sloupce uvnitř pásů bloků), pak nechá náhodně růst klece do sousedních buněk (tak, aby se v kleci neopakovalo číslo) a spočítá jejich součty. Protože součty jsou z opravdového řešení, je instance vždycky splnitelná.

### Testy

```
python3 test_killer_sudoku.py
```

Testuje číslování proměnných, parser a klauzule pro buňky.

## 4. Instance

| soubor | velikost | klecí | výsledek |
|---|---|---|---|
| `small_sat.txt` | 4x4 | 8 | splnitelná |
| `small_unsat.txt` | 4x4 | 8 | nesplnitelná |
| `medium_9x9.txt` | 9x9 | 33 | splnitelná, z generátoru (klece 2-4, seed 1) |
| `hard_9x9.txt` | 9x9 | 22 | splnitelná, z generátoru (klece 2-6, seed 3), těžká jen pro původní kódování |
| `hard_16x16.txt` | 16x16 | 88 | splnitelná, z generátoru (klece 2-5, seed 5), běží přes 10 s |

`small_sat.txt` má řešení:

```
1 2 | 3 4
3 4 | 1 2
----+----
2 1 | 4 3
4 3 | 2 1
```

`small_unsat.txt` - stejné klece, jen klec `b` má součet 4 místo 7. Klece `a` a `b` jsou obě v prvním řádku. Klec `a` (součet 3) musí mít čísla 1 a 2, klec `b` (součet 4) musí mít 1 a 3 (2 + 2 nejde, čísla se v kleci neopakují). Obě by potřebovaly jedničku ve stejném řádku, takže řešení neexistuje.

`hard_9x9.txt` a `hard_16x16.txt` viz experimenty.

## 5. Experimenty

Instance jsou z generátoru, různé velikosti mřížky, velikosti klecí a seedy. Glucose CPU je `CPU time` z `--stats`, celkem je celý běh skriptu. Měřeno na MacBooku.

### Původní kódování (zakázané q-tice)

Na 12 instancích 9x9 (klece 2-6 až 3-7, seedy 1-3) mělo původní kódování 0.4 až 15 milionů klauzulí, `formula.cnf` až 536 MB a celý běh trval až 27 s. U `hard_9x9.txt` Glucose z 11.6 s CPU strávil 11.3 s jen zjednodušováním formule, takže čas nešel na hledání řešení, ale na velikost CNF. Ta záleží na největších klecích: klec o 6 buňkách sama dá přes půl milionu klauzulí. Proto jsem přešel na množiny.

### Nové kódování (povolené množiny)

Stejných 12 instancí 9x9 má teď 13 až 14 tisíc klauzulí (0.2 MB) a Glucose je vyřeší do 0.12 s. Větší mřížky (limit 60 s na jeden běh):

| mřížka | klece | seedy | Glucose CPU |
|---|---|---|---|
| 16x16 | 2-4 | 1-3 | 0.3 až 1.7 s |
| 16x16 | 2-5 | 1-15 | 7x pod 10 s, 2x 10 až 60 s, 6x přes 60 s |
| 16x16, 25x25 | větší klece | 1-3 | všechno přes 60 s |

Srovnání na `hard_16x16.txt` (16x16, klece 2-5, seed 5), kterou jsem vybral jako těžkou instanci:

| | původní | nové |
|---|---|---|
| klauzulí | 12 647 143 | 143 210 |
| `formula.cnf` | 384 MB | 2.2 MB |
| Glucose CPU | 57.4 s | 12.4 s |
| celkem | 74.4 s | 12.6 s |

#### Závěr

S množinami je CNF o 2 až 3 řády menší a 9x9 je pro Glucose triviální. Hranice je teď u 16x16 s klecemi do 5 buněk, kde už je těžké samotné hledání řešení, ne velikost formule.
