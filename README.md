# Killer Sudoku pomocí SAT solveru

Projekt do předmětu NAIL062 Výroková a predikátová logika, MFF UK.

Skript `killer_sudoku.py` řeší Killer Sudoku na mřížce $n \times n$ (kde n je čtverec, tedy 4, 9, 16, ...). Načte instanci ze souboru, zakóduje ji do CNF ve formátu DIMACS, zavolá na to SAT solver Glucose a z modelu, který Glucose najde, vypíše vyplněnou mřížku.

## 1. Popis problému

Killer Sudoku je normální sudoku, ke kterému jsou navíc klece se součty.

Vstup:
- velikost mřížky $n = b^2$ pro nějaké přirozené b, bloky mají velikost $b \times b$
- buňky $(r, c)$, kde $r, c \in \{0, \dots, n-1\}$
- rozdělení buněk na klece $K_1, \dots, K_m$, každá buňka je v právě jedné kleci
- ke každé kleci $K_j$ její součet $s_j$

Řešení je vyplnění každé buňky číslem $g(r, c) \in \{1, \dots, n\}$ tak, aby:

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

Dekódování (`decode_var`) je opačný převod. Od čísla proměnné odečtu 1 a pak pomocí celočíselného dělení a zbytku po dělení n dostanu zpátky v, sloupec a řádek. Z modelu od Glucose beru jen kladné proměnné, teda ty, co jsou pravda.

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
Tohle nejde zapsat jako "ne obě zároveň". Udělal jsem to nejjednodušeji: pro klec s q buňkami projdu všechny možné q-tice čísel a každou, která má špatný součet, zakážu jednou klauzulí. Pro buňky $(r_1, c_1), \dots, (r_q, c_q)$ a q-tici $(v_1, \dots, v_q)$ se špatným součtem:

$$\lnot p^{v_1}_{r_1,c_1} \lor \lnot p^{v_2}_{r_2,c_2} \lor \dots \lor \lnot p^{v_q}_{r_q,c_q}$$

To znamená "není pravda, že buňky mají zároveň přesně tahle čísla". Když zakážu všechny špatné q-tice, zbydou jen ty se správným součtem.

Příklad: klec se 2 buňkami a součtem 3 ve 4x4 má $4 \cdot 4 = 16$ dvojic, správný součet mají jen $(1,2)$ a $(2,1)$, takže vznikne 14 klauzulí.

### Velikost

Pro `small_sat.txt` (4x4) vyjde 568 klauzulí:

- buňka alespoň jedno číslo: 16
- buňka nejvýše jedno číslo: 96
- řádky, sloupce, bloky: 3 x 96 = 288
- klece bez opakování: 36
- součty: 132

Problém jsou součty. Klec s q buňkami má $n^q$ možných q-tic, takže počet klauzulí roste hrozně rychle. Klec 6 buněk ve 9x9 dá $9^6 = 531\,441$ q-tic. Víc v experimentech.

### Alternativy

#### Součet přes povolené množiny

Čísla se v kleci neopakují a u součtu nezáleží na pořadí, takže stačí znát množiny čísel se správným součtem. Třeba klec 3 buněk se součtem 7 ve 4x4 může mít jen $\{1, 2, 4\}$. Takových množin je mnohem méně než $n^q$. Pro každou množinu by se přidala pomocná proměnná "klec používá tuhle množinu" a klauzule, že aspoň jedna množina platí a že když platí, mají buňky čísla z ní. Tohle jsem neimplementoval.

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

CNF se ukládá do `formula.cnf` v aktuální složce. U velkých instancí může mít stovky MB.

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
| `hard_9x9.txt` | 9x9 | 22 | splnitelná, z generátoru (klece 2-6, seed 3), běží přes 10 s |

`small_sat.txt` má řešení:

```
1 2 | 3 4
3 4 | 1 2
----+----
2 1 | 4 3
4 3 | 2 1
```

Dá se zkontrolovat ručně, např. klec `a` je 1 + 2 = 3, klec `g` je 4 + 2 + 1 = 7.

`small_unsat.txt` - stejné klece, jen klec `b` má součet 4 místo 7. Klece `a` a `b` jsou obě v prvním řádku. Klec `a` (součet 3) musí mít čísla 1 a 2, klec `b` (součet 4) musí mít 1 a 3 (2 + 2 nejde, čísla se v kleci neopakují). Obě by potřebovaly jedničku ve stejném řádku, takže řešení neexistuje.

## 5. Experimenty

Instance z generátoru, 9x9, různé velikosti klecí a seedy. "Glucose CPU" je `CPU time` z `--stats`, "celkem" je celý běh skriptu.

| klece | seed | klauzulí | `formula.cnf` | Glucose CPU | celkem |
|---|---|---|---|---|---|
| 2-6 | 1 | 2 226 882 | 68 MB | 7.2 s | 10.4 s |
| 2-6 | 2 | 667 788 | 20 MB | 0.4 s | 1.2 s |
| 2-6 | 3 | 3 172 405 | 97 MB | 11.4 s | 16.2 s |
| 2-7 | 1 | 2 275 757 | 69 MB | 6.2 s | 9.4 s |
| 2-7 | 2 | 10 323 304 | 333 MB | 1.1 s | 17.1 s |
| 2-7 | 3 | 7 687 271 | 260 MB | 3.9 s | 15.3 s |
| 3-6 | 1 | 1 771 568 | 53 MB | 5.8 s | 8.2 s |
| 3-6 | 2 | 369 758 | 9 MB | 0.7 s | 1.1 s |
| 3-6 | 3 | 1 996 033 | 60 MB | 2.5 s | 5.1 s |
| 3-7 | 1 | 12 190 094 | 429 MB | 7.0 s | 26.3 s |
| 3-7 | 2 | 9 837 196 | 358 MB | 1.5 s | 17.0 s |
| 3-7 | 3 | 15 268 442 | 536 MB | 2.4 s | 27.5 s |

Pro porovnání `medium_9x9.txt` (klece 2-4) má 62 447 klauzulí a Glucose ji vyřeší za 0.04 s. 16x16 s klecemi 2-4 má 1.44 milionu klauzulí a trvá asi 5 s, s klecemi 3-5 se CNF nestihla vygenerovat ani za 10 minut.

Jako těžkou instanci jsem vybral `hard_9x9.txt` (klece 2-6, seed 3). Podle `--stats` z 11.6 s CPU času Glucose stráví 11.3 s zjednodušováním formule a má jen 8 484 konfliktů.

#### Závěr

S mým kódováním součtů nezáleží tolik na tom, jak těžké je najít řešení, ale hlavně na tom, jak velká je CNF. A ta záleží na velikosti největších klecí, ne na jejich počtu - `hard_9x9.txt` má méně klecí než `medium_9x9.txt`, ale má 6 klecí o 6 buňkách a každá z nich sama dá přes půl milionu klauzulí. Pro větší instance by bylo potřeba kódování přes povolené množiny.
