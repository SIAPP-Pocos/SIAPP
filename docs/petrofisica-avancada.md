# Petrofísica avançada de testemunho (2.5)

Permeabilidade relativa, pressão capilar e propriedades elétricas (a, m e n), das planilhas da pasta
`Dados de Rochas e Fluidos/PETROFISICAAVANCADA` do REATE. Código: `motor/petrofisica_avancada.py`, `ui/js/petrofisica_avancada.js`.
Testes: `tests/test_petrofisica_avancada.py` (planilhas sintéticas).

## O que o REATE traz

Conferido em 31/12/2026 com as 88 planilhas de oito bacias (Alagoas, Espírito Santo, Parnaíba, Potiguar, Recôncavo, São Francisco, Sergipe
e Solimões). O SIAPP lê 83 como petrofísica avançada e 3 como gama do testemunho. As outras 2 trazem difração de raios X e permeabilidade
pontual, e aparecem como não lidas.

| Origem | Como é | O que muda entre elas |
|---|---|---|
| Tabelas da Petrobras | Uma linha por ponto da curva, com "Fluido deslocante" no cabeçalho | Ordem das colunas, acentos, número ou texto com vírgula, "Topo(m)" no lugar da profundidade |
| Core Lab, centrífuga | Uma folha por ensaio de gás e salmoura | Profundidade escrita em pés, mas em metros |
| Core Lab, mercúrio | Uma folha por amostra, com a pressão de entrada | |

## Como é lido

- O tipo de ensaio sai das **colunas**, não do nome do arquivo. Um arquivo pode ter várias amostras.
- **Unidade da permeabilidade.** Muitos cabeçalhos dizem "Permeabilidade absoluta (%)". O valor é mD: os mesmos ensaios aparecem em outra
  planilha com mD.
- **Profundidade em pés que é em metros.** No 3-PGN-5-MA, a planilha diz 1.364,25 pés e o relatório final do poço tem testemunho de 1.361 a
  1.379 m. O SIAPP toma como metros e avisa em cada ensaio.
- **De que fluido é a saturação da pressão capilar.** A planilha só diz "Saturação (%)". A do fluido que molha a rocha cai quando a pressão
  sobe, e a do outro sobe. O SIAPP deduz pelo sentido da curva e escreve no gráfico. Quando a curva vai e volta, não deduz.
- **Repetição.** O mesmo ensaio em dois arquivos aparece uma vez. Se os valores diferem, ficam os dois.
- A mesma amostra duas vezes seguidas na planilha vira duas curvas ("1ª vez na planilha", "2ª vez").

## Avisos

O valor nunca é corrigido. O SIAPP avisa quando:

| Aviso | Regra |
|---|---|
| Curva que volta | kr de quem entra cai, ou kr de quem sai sobe, mais de 2 pontos percentuais; saturação que volta mais de 2 pontos com a pressão subindo |
| Fluxo que não combina | A razão de viscosidades de cada ponto, tirada do fluxo fracionário, foge mais de 3 vezes da mediana do ensaio. Não vale com gás, que se expande |
| Saturação impossível | Fora de 0 a 100% |
| m ou n fora do comum | m fora de 1 a 4, n fora de 1 a 6 |

Exemplo real: no 7-PTS-5-RN, a amostra de 1.180,58 m vem duas vezes. Na primeira, a vírgula se perdeu em vários valores (51,7 no lugar de
0,0517), e os dois primeiros avisos aparecem. Na segunda, não.

Fluxo fracionário: `f = 1 ÷ (1 + (kr de quem sai ÷ kr de quem entra) · (μ de quem entra ÷ μ de quem sai))`. A razão de viscosidades é a mesma no
ensaio inteiro, e é por ela que os pontos são comparados.

## Onde é usado

- **Ficha do poço**: três blocos, com tabela, uma curva por vez, avisos e exportação em CSV.
- **Avaliação de formação**: a, m e n medidos aparecem ao lado dos campos. Sem medida no poço, aparecem os de outros poços da mesma bacia, com
  os nomes. Nada muda nos campos até você clicar em **Usar**. O valor sugerido é a mediana.

## Limites

- A pressão capilar não é convertida para os fluidos do reservatório: faltariam a tensão interfacial e o ângulo de contato.
- A permeabilidade relativa não vai para a exportação do modelo 3D.
