# Sismograma sintético

Como as camadas do poço apareceriam na sísmica. Fica em Perfis, no quadro **Sismograma sintético**, abaixo do gráfico.
Código: `motor/sintetico.py`, `ponte/sintetico.py`, `ui/js/sintetico.js`.

## O que entra

| Dado | De onde | Se faltar |
|---|---|---|
| Sônico (Δt) | qualquer perfil já aberto do poço | não há sismograma |
| Densidade | qualquer perfil já aberto do poço, mesmo em outro arquivo | dá para estimar do sônico pela correlação de Gardner, com aviso |
| Tempo × profundidade | [sísmica de poço](checkshot.md) lida; sem ela, a tabela do [AGP](agp.md) do próprio poço (2.4) | o tempo começa em zero no topo do perfil, com aviso |
| Profundidade vertical | direcional do poço; sem ele, a tabela da sísmica de poço | usa a profundidade medida, com aviso |
| Topos | os que você marcou e os do AGP; sem AGP, os do RFP com nome | o sismograma sai sem topos |

A frequência vem em 30 Hz só como ponto de partida: troque pela da sísmica que você vai comparar.

## A conta

1. As duas curvas vão para uma grade de meio pé. Ficam de fora leituras que não são de rocha (Δt fora de 35 a 250 µs/pé,
   densidade fora de 1,2 a 3,3 g/cm³). Falha maior que 5 m é ligada em linha reta, para o tempo poder ser somado, e o trecho
   aparece sombreado.
2. V = 304.800 ÷ Δt e Z = ρ · V.
3. TWT = Σ 2.000 · Δz ÷ V, com Δz vertical.
4. Com dois ou mais níveis de tempo medido (sísmica de poço ou AGP), a diferença entre o tempo dele e o do sônico é repartida em linha reta entre os
   níveis. Se isso fizesse o tempo andar para trás, vale só o tempo medido.
5. Z vai para intervalos de 1 ms (média geométrica) e R = (Z₂ − Z₁) ÷ (Z₂ + Z₁).
6. R convoluído com a ondícula de Ricker de fase zero: w(t) = (1 − 2π²f²t²) · e^(−π²f²t²).

Polaridade normal: aumento de impedância dá pico. A espessura mínima é λ ÷ 4 = V ÷ (4 · f).

Na tabela dos topos, Z acima e abaixo são as médias nos 10 m de cada lado. O reflexo é o pico ou vale mais forte a até um quarto
de período do topo, comparado com o maior do trecho: forte a partir de 50%, média a partir de 20%. Os limites são escolha do SIAPP.

## Limites

- Sem múltiplas, absorção, ruído nem efeito de afastamento. É um modelo feito do perfil, não uma sísmica medida.
- Poço arrombado e salto de ciclo do sônico criam reflexos que não existem. O SIAPP não corrige as curvas.
- Trecho horizontal ou ascendente é recusado: a conta é de incidência vertical.
- Testado com camadas inventadas de resposta conhecida. Falta comparar com o sismograma de outro programa num poço real.

## Referência

Gardner, G. H. F.; Gardner, L. W.; Gregory, A. R. (1974). Formation velocity and density: the diagnostic basics for
stratigraphic traps. *Geophysics*, 39(6), 770–780. ρ = 0,23 · V^0,25, com V em pé/s e ρ em g/cm³.
