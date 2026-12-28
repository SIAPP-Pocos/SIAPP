# Sísmica de poço — checkshot (tempo × profundidade)

*SIAPP 0.42 — bloco 9, item 6.* Código: `motor/checkshot.py`.

Na pasta "Sismica de Poco" do REATE vêm o SEG-Y empilhado (`<poço>_asr-3_stack.sgy`, um traço por componente
em cada nível), o registro de campo tiro a tiro (`_raw.sgy`) e o relatório da empresa (PDF). O SIAPP lê **só o
cabeçalho de cada traço** — não o sinal: profundidade do receptor, posição e profundidade da fonte, tempo de chegada.

## Onde estão os campos

A sísmica de poço usa posições fora do padrão SEG-Y, e o próprio cabeçalho textual as declara (Halliburton):

```
C35 SeismicDatumElev@57,Microseconds@205
C36 Receiver:MD@173,TVD@181,RefElev@185,RCX@81,RCY@85
C37 Source:SCX@73,SCY@77,SD@193,RefElev@189,S2Monitor@197
C38 Times(us):pick@209,ref@213,DatumCorr@225,ExtDelay@221,1stSamp@217
```

A READ Well Services escreve o mesmo mapa com `=` e outros nomes (`MD=173`, `reference elev=185`, `source to datum=225`);
os dois são entendidos (2.3).

O SIAPP lê esse mapa (ASCII ou EBCDIC) e cada campo como inteiro de 4 bytes; elevações e profundidades com o
escalar de elevação, coordenadas com o de coordenadas, tempos em microssegundos. Um SEG-Y sem o mapa é recusado com
o motivo. Só entram os SEG-Y da pasta "Sismica de Poco" ou com checkshot/VSP no nome (um cubo sísmico 3D, com
milhões de traços, não é varrido).

## O cálculo

Por nível (o mesmo do "FULL PROFILE DATA" do relatório):

| Grandeza | Como |
|---|---|
| distância vertical fonte → receptor (dz) | TVD − (elevação da mesa − elevação da fonte); elevação da fonte = referência − profundidade da fonte |
| afastamento (SGO) | distância horizontal entre fonte e receptor |
| tempo vertical Tv | Tt × dz / √(dz² + SGO²), com Tt = pick + atraso externo (raio reto) |
| Tcorr | Tv + Ts (correção da fonte ao datum sísmico, campo DatumCorr) |
| TWT | 2 × Tcorr |
| TVDSD | TVD abaixo do datum sísmico |
| Vméd, Vint | TVDSD / Tcorr; diferença de TVDSD / diferença de Tcorr entre níveis vizinhos |

No 1-BRSA-1304-BA (23 níveis de 90,6 a 1.944 m), a tabela confere com a do relatório da Halliburton: a 1.944 m,
Tcorr 0,6385 s, TWT 1.277 ms, Vméd 3.032 m/s, Vint 4.263 m/s (relatório: 4.264).

## Tiro a tiro não vira tabela (2.3)

O registro de campo é reconhecido pelo nome (`_raw`) ou pelo conteúdo: no nível típico, dois ou mais registros na mesma
profundidade. Ele aparece na lista de documentos, com um aviso, e não gera tabela. Até a 2.2, um arquivo assim sem `raw` no nome
virava tabela com o tempo do primeiro tiro de cada nível, e o resultado estava errado. Ao abrir o projeto, a 2.3 relê esses arquivos
e tira a tabela antiga.

Também não vira tabela o arquivo em que o tempo **cai** mais de 5 ms de um nível para outro mais fundo. Quedas menores ficam, com aviso.
Quando a fonte está a 1 m ou mais do datum sísmico e o arquivo traz `DatumCorr` igual a zero, um aviso diz que o relatório pode ter
tempos alguns milissegundos diferentes.

## Conferência com 110 arquivos do REATE (28/12/2026)

Todos os `.sgy` e `.segy` achados nos levantamentos de Potiguar, Sergipe, Alagoas e Tucano Sul: 110 arquivos de 22 poços, 103 deles na
Potiguar. Os 110 abrem na tela de linha sísmica. Para a tabela de tempo:

| Caso | Poços | O que o SIAPP faz |
|---|---|---|
| Empilhado, com o mapa | 3-BRSA-1283-AL | tabela, com aviso da correção até o datum: o relatório da empresa soma 3,8 ms ao tempo de ida, o arquivo não |
| Tiro a tiro, com o mapa | 3-BRSA-1283-AL (raw), 1-BRSA-288A, 309, 352, 362 e 368-RN, 1-PTX-2-RN, 3-BRSA-345 e 393-RN, 7-CAM-907 e 1122-RN | sem tabela |
| Tempos sem sentido | 6-BRSA-389-RN (2,3 s a 325 m e 0,17 s a 1.303 m) | sem tabela |
| Sem o mapa | os outros | recusado: o arquivo não diz onde está o tempo |

Por que não corrigir o tiro a tiro: nos arquivos de 7-CAM-1122-RN, 3-BRSA-393-RN e 1-BRSA-352-RN, o tempo está gravado no tiro seguinte e
com o atraso do disparo somado; desfeito isso, confere com o relatório a 0,3 ms. A mesma conta erra cerca de 4 ms no 3-BRSA-345-RN, 13 ms no
1-PTX-2-RN, 11 ms no 7-CAM-907-RN e um nível inteiro no 1-BRSA-362-RN e no 368-RN, e nada no arquivo diz qual é o caso. A versão anterior
dava 129,0 ms a 114 m no 7-CAM-1122-RN; o relatório diz 50,5 ms.

Arquivos da Schlumberger (como 1-INT-1-AL, 1-IMET-12-RN e 1-BRSA-531-RN) guardam o tempo em outra posição, sem declarar. Em alguns é o tempo de
ida; no 1-PTX-13-RN, o de ida e volta. Por isso continuam recusados. Nesses casos a tabela pronta está no relatório da empresa, em PDF.

## Onde é usado

- **Ficha do poço**: tabela, gráficos TWT × profundidade e velocidade intervalar × profundidade, e "Exportar a
  tabela (CSV)" (`exportacoes/<poço>/checkshot_tempo_profundidade.csv`, com MD, TVD, TVDSD, Tcorr, TWT, Vméd e
  Vint — para levar à sísmica de superfície);
- **Perfis**: a leitura do mouse mostra o TWT de cada profundidade (interpolado entre os níveis);
- a sigla do poço na operadora, do cabeçalho textual, vira apelido.
