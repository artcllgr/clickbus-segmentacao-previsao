# Passo 6: previsão de recompra e do próximo trecho (desafios 2 e 3)

Gerado por `src/05_previsao_recompra.py`, `src/06_previsao_trecho.py` e `src/07_gerar_previsoes.py` (funções comuns em `src/prev_comum.py`). Os números agregados ficam em `docs/resultados/`. As previsões por cliente ficam só no computador (`data/previsao/`).

## Resumo em 30 segundos

- **Quem vai comprar (30 dias):** se a empresa fizer uma campanha só para os **10% de clientes com maior nota**, alcança **61% de todos os clientes que vão comprar no mês**. Uma lista aleatória do mesmo tamanho alcançaria 10%.
- **Quem vai comprar (7 dias):** os 10% com maior nota concentram **69%** dos compradores da semana.
- **As chances são confiáveis:** quando o modelo diz "18% de chance", cerca de 17% dos clientes compram de fato. Isso permite prever volume: para abril/2024 o modelo espera **cerca de 16 mil clientes da base comprando em 30 dias**.
- **Qual trecho:** o modelo acerta a rota da próxima compra **na 1ª tentativa em 36% dos casos** e **entre as 3 primeiras em 60%**. A melhor regra simples acerta 30% na 1ª tentativa.
- **O que não funcionou:** prever o **dia exato** da próxima compra. O modelo erra em média 22 dias, quase o mesmo que chutar a mediana (23 dias). Por isso a resposta para "quando" é dada em janelas: 7, 30 ou 90 dias.

## Como foi testado

A pergunta da empresa é sempre sobre o futuro, então o teste também precisa ser no futuro:

1. **Foto do cliente numa data de corte.** Para cada dia 1º de mês, de jan/2021 a mar/2024, calculamos as informações de cada cliente usando **só as compras anteriores** àquela data: há quantos dias comprou, quantas vezes comprou em 7, 30, 90 e 365 dias, o intervalo típico entre compras, se costuma comprar nesta época do ano, quantos feriados caem nos próximos dias, as rotas que costuma fazer etc. (55 informações por cliente).
2. **Resposta conhecida depois.** Para cada foto, olhamos se o cliente comprou nos 7 e nos 30 dias seguintes.
3. **Teste mês a mês.** Para cada mês de teste (abr/2023 a mar/2024), o modelo é treinado só com fotos cujo resultado **já era conhecido antes** daquele mês. Depois ele dá a nota de cada cliente e conferimos quem comprou. São 12 testes independentes, um para cada mês, cobrindo todas as estações e o fim de ano.
4. **Comparação justa.** O modelo é comparado com o que uma empresa faria sem ele: (a) priorizar quem comprou há menos tempo e (b) priorizar quem mais comprou no último ano. Também comparamos com uma regressão logística, um modelo mais simples.

O modelo principal é um *gradient boosting* (`HistGradientBoostingClassifier`, scikit-learn). Para treinar mais rápido, usamos todos os compradores e uma amostra de 10% dos não compradores, com peso 10 para estes, o que mantém as probabilidades na escala real.

## Desafio 2: o cliente vai comprar nos próximos 30 dias?

Em um mês típico, **2,9% dos clientes da base compram** (cerca de 15 mil de 528 mil). Média dos 12 meses de teste:

| Método | AUC | % dos compradores alcançados com 5% da base | com 10% | com 20% | Acerto no 1% com maior nota |
|---|---|---|---|---|---|
| Regra: comprou há menos tempo | 0,853 | 40,0% | 56,6% | 74,1% | 35,7% |
| Regra: mais compras no último ano | 0,855 | 41,7% | 56,6% | 75,0% | 45,5% |
| Regressão logística | 0,866 | 45,3% | 60,6% | 76,1% | 53,0% |
| **Modelo (gradient boosting)** | **0,868** | **45,9%** | **61,0%** | **76,3%** | **53,6%** |

Como ler: "com 10%" quer dizer que, se a empresa escolher os 10% de clientes com maior nota (cerca de 53 mil pessoas), 61% de todos os que vão comprar no mês estarão nessa lista.

**O ganho em números de negócio.** Com uma campanha do mesmo tamanho (10% da base), o modelo alcança 4,4 pontos a mais de compradores do que a melhor regra simples, **cerca de 650 compradores a mais por mês**. No topo da lista o ganho é maior: entre o 1% com maior nota, 53,6% compram, contra 45,5% da melhor regra (**+18%**).

**Estabilidade.** O resultado se repetiu nos 12 meses: o alcance com 10% da base variou de 54% (dezembro, quando muitos clientes novos ou sumidos voltam a viajar) a 65% (maio).

### As chances são confiáveis?

Clientes divididos em 10 faixas pela nota, juntando os 12 meses de teste (faixa 1 = 10% com maior chance):

| Faixa | Chance média prevista | Taxa real de compra | % dos compradores | % acumulado |
|---|---|---|---|---|
| 1 | 18,1% | 17,3% | 60,7% | 60,7% |
| 2 | 4,3% | 4,4% | 15,4% | 76,0% |
| 3 | 2,2% | 2,4% | 8,3% | 84,3% |
| 4 | 1,4% | 1,4% | 5,1% | 89,4% |
| 5 | 1,0% | 0,9% | 3,3% | 92,7% |
| 6 a 10 | 0,2% a 0,7% | 0,2% a 0,7% | 7,3% | 100% |

A chance prevista e a taxa real ficam praticamente iguais em todas as faixas. Na prática isso permite duas coisas: **estimar quantas vendas uma campanha deve gerar** e **não gastar com a metade de baixo da base**, que reúne só 7% dos compradores.

## Desafio 2: e nos próximos 7 dias?

Em uma semana típica, só 0,9% dos clientes compram, então a tarefa é mais difícil. Mesmo assim:

| Método | AUC | % alcançados com 5% da base | com 10% | com 20% | Acerto no 1% com maior nota |
|---|---|---|---|---|---|
| Regra: comprou há menos tempo | 0,876 | 50,2% | 65,2% | 79,8% | 17,8% |
| Regra: mais compras no último ano | 0,874 | 48,3% | 62,4% | 80,3% | 19,7% |
| Regressão logística | 0,886 | 54,8% | 68,6% | 81,2% | 23,7% |
| **Modelo (gradient boosting)** | **0,888** | **55,4%** | **68,9%** | **81,3%** | **24,1%** |

Os 10% com maior nota concentram 69% dos compradores da semana, e a chance prevista também bate com a real (faixa 1: 6,6% previsto, 6,3% real).

## O que mais pesa na previsão

Medido embaralhando cada informação e vendo o quanto o modelo piora (mês de teste mar/2024):

1. **Há quantos dias o cliente comprou** (de longe a mais importante).
2. **Ritmo de compras no último ano** (compras por mês).
3. **Compras nos últimos 180 dias e no último ano.**
4. **Atraso em relação ao próprio ritmo**: o cliente que costuma comprar a cada 30 dias e está há 35 sem comprar está "atrasado".
5. Número de dias diferentes em que já comprou.

Ou seja, o modelo confirma a lógica da segmentação (recência e frequência), mas combina as informações de forma mais fina, por exemplo o ritmo pessoal de cada cliente.

## Extra do desafio 2: em quantos dias?

Testamos prever o número exato de dias até a próxima compra para quem compra nos 90 dias seguintes (4 meses de teste):

| Método | Erro médio (dias) | Acerto da faixa (até 6 dias / 7 a 29 / 30 a 89) |
|---|---|---|
| Chutar a mediana (34 dias) | 23,3 | 53,6% |
| Ritmo pessoal (intervalo típico menos a espera atual) | 33,4 | 35,4% |
| Modelo | 21,9 | 54,0% |

O modelo é só um pouco melhor que chutar a mediana. **Com estes dados, o dia exato não é previsível**: a base não tem a data da viagem, só a da compra, e o momento da compra dentro de um trimestre varia muito. Por isso, nas previsões finais, o "quando" é respondido com **as chances em 7, 30 e 90 dias**, que são bem calibradas, e com a janela mais provável. Preferimos entregar menos, mas algo em que dá para confiar.

## Desafio 3: qual será o próximo trecho?

**Como funciona.** Para cada cliente montamos uma lista de rotas candidatas: as que ele já fez, as voltas delas e as rotas mais compradas saindo dos lugares por onde ele já passou (cerca de 18 por cliente). O modelo dá uma nota para cada candidata, considerando quantas vezes o cliente fez a rota, há quanto tempo, se é a volta da última viagem, se a última compra já incluía a volta, a popularidade da rota e se ela costuma crescer nesta época do ano.

**Teste.** Mesmo esquema do desafio 2: 12 meses de teste, treino só com o passado. Avaliamos quem já tinha histórico e comprou nos 30 dias seguintes (cerca de 15 mil clientes por mês).

| Método | Acerta na 1ª tentativa | Acerta entre as 3 primeiras | Entre as 5 primeiras |
|---|---|---|---|
| Regra: repetir a última rota | 27,0% | 56,7% | 63,0% |
| Regra: última rota ou a volta dela | 28,0% | 58,1% | 63,9% |
| Regra: rota mais frequente | 30,3% | 57,0% | 63,2% |
| **Modelo (gradient boosting)** | **35,9%** | **60,0%** | **65,7%** |

O modelo acerta **18% mais vezes na 1ª tentativa** do que a melhor regra, e ganhou em todos os 12 meses.

**Por tipo de cliente:**

| Cliente | Regra (rota mais frequente), 1ª tentativa | Modelo, 1ª tentativa | Modelo, entre as 3 primeiras |
|---|---|---|---|
| Comprou 1 vez | 24,7% | 28,1% | 47,0% |
| 2 a 5 compras | 27,4% | 33,3% | 56,4% |
| 6 compras ou mais | 35,5% | 41,8% | 69,2% |

**O limite do que dá para prever.** Em 28% dos casos o cliente vai para uma rota que nunca fez e que não está entre as mais compradas dos lugares por onde passou. Nenhum método baseado no histórico acerta esses casos, então o teto prático fica perto de 72%.

**A chance também é confiável:** o modelo dá em média 34,9% de chance para a rota principal, e ela acerta 35,9% das vezes.

## Juntando os dois (extra do desafio 3)

O arquivo final combina as duas respostas: **chance de comprar em 30 dias × chance de a compra ser na rota principal**. Exemplo de uso: "clientes com mais de 30% de chance de comprar a rota Local 0002 → Local 0020 neste mês" vira uma lista pronta para uma oferta daquela rota.

## Previsões finais (02/04/2024)

Modelos treinados com tudo o que já tinha resultado conhecido até 02/04/2024 e aplicados aos 581.751 clientes com histórico.

| Grupo (passo 3) | Clientes | Compradores esperados em 30 dias | Chance média | % dos compradores esperados | Clientes na lista de 50 mil |
|---|---|---|---|---|---|
| Fiéis | 36.185 | 4.382 | 12,1% | 26,8% | 22.925 |
| Campeões | 14.264 | 4.249 | 29,8% | 26,0% | 13.528 |
| Novos e promissores | 61.211 | 3.181 | 5,2% | 19,5% | 11.113 |
| Em risco | 92.773 | 2.357 | 2,5% | 14,4% | 2.214 |
| Perdidos | 312.541 | 1.454 | 0,5% | 8,9% | 0 |
| Compra única esfriando | 64.475 | 568 | 0,9% | 3,5% | 0 |
| Possível revendedor | 302 | 160 | 53,0% | 1,0% | 220 |
| **Total** | **581.751** | **16.350** | **2,8%** | **100%** | **50.000** |

A previsão conversa com a segmentação: Campeões e Fiéis são 8,7% dos clientes, mas devem gerar 53% das compras do mês. Ela também mostra o que a segmentação sozinha não mostra. Dentro de "Em risco" há 2.214 clientes com chance alta o bastante para entrar na lista dos 50 mil, e eles podem ser priorizados na reativação.

**Arquivos gerados** (em `data/previsao/`, fora do GitHub):

- `previsoes_todos_clientes.csv`: os 581.751 clientes.
- `previsoes_50k.csv`: os **50 mil clientes com maior chance de comprar em 30 dias**. Juntos, devem fazer cerca de 9.700 compras, 59% do total previsto, e a menor chance da lista é 7%.

Colunas: `cliente_hash` (id original da base), chances de compra em 7, 30 e 90 dias, `faixa_prioridade` (1 a 10), `quando_mais_provavel`, as 3 rotas mais prováveis (código anonimizado e hash original de origem e destino) com a chance de cada uma, `chance_compra_30d_na_rota1`, dias desde a última compra e total de compras.

## Como usar na empresa

- **Campanha mensal de recompra:** enviar para a faixa 1 (10% da base) e usar a soma das chances para estimar quantas vendas esperar.
- **Oferta de rota:** usar a rota 1 (ou as 3 rotas) de cada cliente na peça da campanha, como "sua próxima viagem para Local X".
- **Economia:** não investir mídia paga nas faixas 6 a 10, que juntas trazem só 7% dos compradores.
- **Rotina:** refazer as fotos e retreinar todo mês. O processo inteiro roda em cerca de 50 minutos num notebook comum.
- **Acompanhar:** comparar todo mês a chance prevista com a taxa real por faixa. Se as duas se afastarem, o comportamento dos clientes mudou e o modelo precisa de revisão.

## Limitações

- **Clientes novos:** quem nunca comprou não tem histórico e fica fora da previsão. Nos meses testados, de 21% (junho) a 43% (dezembro) dos compradores eram clientes novos.
- **Data da viagem:** a base tem a data da compra, não a da viagem. Isso limita a previsão do dia exato.
- **Locais anonimizados:** os locais aparecem como códigos. Com os nomes das cidades daria para usar distância, região e eventos locais.
- **Dezembro e janeiro** são os meses mais difíceis: muitas pessoas viajam para destinos novos. O modelo continua melhor que as regras, mas o acerto cai alguns pontos.
- **Modelo simples ou complexo:** a regressão logística ficou muito perto do modelo principal. Se a empresa preferir algo mais fácil de explicar e manter, ela é uma boa alternativa com perda pequena.
