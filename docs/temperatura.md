# Mapa de temperatura (2.3)

Mapa › **Temperatura dos poços**. Código: `motor/temperatura.py`, `ponte/temperatura.py`, `ui/js/temperatura.js`. Testes:
`tests/test_temperatura.py`.

## De onde vem

A seção "temperatura extrapolada" do AGP: °F, profundidade medida e o método. Vale um AGP por poço (o mesmo que a ficha mostra
primeiro). Na mesma profundidade, a leitura corrigida ("LACHENBRUCH & BREWER") passa à frente da marcada "DADO NAO REVISTO".

## A conta

- `T(°C) = (°F − 32) · 5 ÷ 9`; `G = (T − Ts) ÷ z · 1000`, com a leitura mais funda do poço.
- `z` é a vertical do arquivo direcional; sem ele, a profundidade medida.
- `Ts` é a temperatura do terreno, informada pela pessoa. Os 25 °C iniciais são um valor de partida, não uma medida. Um grau a mais muda
  o gradiente em 0,5 °C/km num poço de 2.000 m e em 2 °C/km num de 500 m; por isso a profundidade mínima é 500 m.
- Temperatura numa profundidade: linha reta entre o terreno e as leituras. Nada abaixo da mais funda.
- Por bacia: mediana, 25% e 75% (com 4 poços ou mais) e a reta de mínimos quadrados T × z (com 10 poços ou mais e 1.000 m de diferença),
  que dá a temperatura do terreno sem usar a informada. Se der um valor sem sentido, o gradiente muda dentro da bacia ou com a
  profundidade, e a reta não vale.

## O gradiente do AGP não serve

O campo "GRADIENTE GEOTERMICO (GRAU F/M)" é a temperatura dividida pela profundidade, como se a superfície estivesse a 0 °F. Em 52
leituras de 14 bacias (AGPs públicos do REATE, 28/12/2026), `T − gradiente × profundidade` ficou entre −1,5 e 1,8 °F, que é o
arredondamento. Exemplo: 146,8 °F a 1.499,6 m vem com 0,098 °F/m (54 °C/km); com o terreno a 25 °C são 26 °C/km.

## Limites

- Fora: poço no mar (faltam a lâmina d'água e a temperatura do fundo), leitura rasa, gradiente zero, negativo ou acima de 100 °C/km. A tela
  conta quantos são.
- "Dado não revisto" pode estar frio: a lama esfria o poço. Há uma caixa para deixar de fora.
- A profundidade conta da mesa rotativa, alguns metros acima do terreno.
- O mapa mostra pontos. Não pinta a área entre os poços.
