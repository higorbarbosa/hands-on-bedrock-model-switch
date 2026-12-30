# Hands-on | Como trocar modelos do Amazon Bedrock com AWS AppConfig e AWS Lambda

[English](README.md) · **ModelSwitch** · AIP-C01 · Skill 1.2.2

Quando uma equipe quer experimentar um modelo de linguagem, é comum começar pelo playground. Depois de explorar algumas respostas, vem a dúvida de como testar esse modelo na aplicação que o cliente usa.

Se o identificador do modelo estiver no código, até um teste simples exige publicar uma nova versão da aplicação. Com o **AWS AppConfig**, você pode guardar essa escolha em um arquivo de configuração, manter o histórico e decidir quando cada ambiente recebe a mudança.

Vamos enviar o mesmo pedido a três modelos Amazon Nova, testar uma configuração inválida e voltar à escolha inicial. Dá para fazer tudo pelo console da AWS.

## Conhecendo o ModelSwitch

Imagine que você trabalha no catálogo de uma loja e precisa escrever uma descrição curta em inglês para a garrafa Coast. Você já tem capacidade, material, acabamento e tipo de tampa. O **ModelSwitch** é uma pequena função em Python que transforma essa ficha em um rascunho para revisão. A aba **Test** do Lambda faz o papel do formulário da loja.

Leia o resultado como se fosse publicar o anúncio. O texto menciona a tampa? Promete que a garrafa não vaza sem que a ficha diga isso? Depois, confira qual modelo escreveu a descrição.

## Arquitetura

![Duas formas de escolher o modelo](architecture/1-pt.png)

*Duas formas de escolher o modelo*

No caminho superior, **1** a função Lambda sempre chama **2** o Micro. Vamos construir o caminho de baixo. **3** O AppConfig fornece o identificador, **4** a função Lambda lê esse valor e **5** o Bedrock executa um único modelo por pedido.

![O que acontece quando você clica em Test](architecture/2-pt.png)

*O que acontece quando você clica em Test*

**1** O ambiente Development disponibiliza a versão implantada do perfil Model. **2** A extensão do AppConfig roda junto com o Python e entrega o JSON em cache pela porta local 2772. **3** O Python envia o identificador e os parâmetros de geração à API Converse do Bedrock. **4** O CloudWatch Logs registra modelo, tokens, latência e um trecho do hash do arquivo Python.

<details>
<summary>Request flow · Fluxo da requisição</summary>

```mermaid
flowchart LR
  A[AppConfig] --> B[Local agent]
  B --> C[Lambda]
  C --> D[Bedrock Converse]
  C --> E[CloudWatch Logs]
```

</details>

## Pré-requisitos

- Conta AWS com acesso à região **US East (N. Virginia)**, `us-east-1`, e aos modelos Nova Micro, Lite e Pro.
- Permissões para gerenciar os recursos do AppConfig, função Lambda, papel e políticas IAM do exercício, passar o papel ao Lambda e gerenciar o grupo de logs. Prefira uma conta de laboratório.
- Reserve uma pequena margem para inferência, consultas de configuração, Lambda e logs. Evite repetições desnecessárias e faça a limpeza. Você não precisa instalar nada.

## Conhecendo a estrutura do projeto

Abra cada arquivo no GitHub e use **Copy raw file** quando chegar à etapa correspondente. Vale deixar o repositório aberto ao lado do console.

- 📂 **config/** · 📄 [schema.json](config/schema.json) define as regras para [Micro](config/micro.json), [Lite](config/lite.json), [Pro](config/pro.json) e o [teste negativo](config/invalid.json).
- 📂 **code/** · 📄 [lambda_function.py](code/lambda_function.py) faz a chamada, [policy.json](code/policy.json) limita o acesso e [event.json](code/event.json) mantém a ficha do produto igual em todos os testes.
- 📂 **architecture/** · Três diagramas nos dois idiomas.

☁️ Você vai criar uma aplicação no AppConfig com ambiente, perfil hospedado e estratégia de implantação. Depois, vai configurar uma função Lambda com uma camada e um papel IAM. A primeira execução gera logs. Os modelos Nova já são oferecidos pelo Bedrock.

## Passo a passo

### 1. Prepare um ambiente de teste

Abra **AWS AppConfig → Applications → Create application**. Os nomes abaixo formam o caminho que o Python consulta, então respeite as maiúsculas. Se já existir uma aplicação ModelSwitch, use outro ambiente de laboratório.

![Lista de aplicações do AppConfig](images/infra-console-01.png)

*Lista de aplicações do AppConfig*

Digite **ModelSwitch** e clique em **Create application**. É aqui que vamos organizar as configurações do catálogo.

![Nome da aplicação do catálogo](images/infra-console-02.png)

*Nome da aplicação do catálogo*

Anote o **Application ID** para a política IAM. Abra **Environments** e clique em **Create environment**.

![Detalhes da aplicação e aba de ambientes](images/infra-console-03.png)

*Detalhes da aplicação e aba de ambientes*

Use **Development**. Deixe os monitores em branco porque faremos o retorno manualmente. Crie o ambiente e anote o ID nos detalhes ou na URL após `environments/`.

![Development é o destino das nossas implantações](images/infra-console-04.png)

*Development é o destino das nossas implantações*

### 2. Defina a configuração e os limites

Volte a **ModelSwitch → Configuration Profiles and Feature Flags → Create configuration**. Escolha **Freeform** para guardar os três parâmetros em um único JSON.

![Freeform permite definir a estrutura do documento](images/infra-console-05.png)

*Freeform permite definir a estrutura do documento*

Chame o perfil de **Model**. É por esse nome que a função encontra os parâmetros mesmo quando os valores mudam.

![Model é o nome do perfil](images/infra-console-06.png)

*Model é o nome do perfil*

Selecione **AWS AppConfig hosted configuration store**. Assim, o próprio AppConfig guarda as versões.

![Armazenamento do histórico no AppConfig](images/infra-console-07.png)

*Armazenamento do histórico no AppConfig*

Escolha **JSON** e cole [micro.json](config/micro.json). A temperatura de 0,3 reduz a aleatoriedade, mas as respostas ainda podem variar. O teto de 300 tokens limita a saída. Já o pedido de menos de 30 palavras está no texto enviado ao modelo.

![Valores iniciais para o Nova Micro](images/infra-console-08.png)

*Valores iniciais para o Nova Micro*

Clique em **Add validator → JSON** e cole [schema.json](config/schema.json) no segundo editor. O esquema aceita três identificadores, temperatura de 0 a 1 e saída de 1 a 300 tokens.

![O JSON Schema define os intervalos permitidos](images/infra-console-09.png)

*O JSON Schema define os intervalos permitidos*

Clique em **Next**. Confira o modelo e o validador em seus respectivos campos e escolha **Save and continue to deploy**.

![Revisão do perfil e da primeira versão](images/infra-console-10.png)

*Revisão do perfil e da primeira versão*

### 3. Ative o Micro

Clique em **Create deployment strategy**. Use **ModelSwitchInstant**, **Linear**, **100%**, **0 minutos** em Deployment time e **0 minutos** em Bake time. Essa estratégia libera a mudança de uma vez e dispensa o período de observação. Reserve-a para este laboratório.

![Configuração imediata para um único consumidor de teste](images/infra-console-11.png)

*Configuração imediata para um único consumidor de teste*

Crie a estratégia. Selecione **Development**, versão **1** e **ModelSwitchInstant**. Clique em **Start deployment**.

![Confira ambiente e versão antes de iniciar](images/infra-console-12.png)

*Confira ambiente e versão antes de iniciar*

Aguarde **Complete**. Salvar uma versão atribui um número a ela. É a implantação que a disponibiliza no ambiente.

![Primeira implantação concluída](images/infra-create-13.png)

*Primeira implantação concluída*

Abra **Model** e anote o **Configuration profile ID** acima das abas. Vamos usar os três IDs na etapa 5.

![Identificador do perfil e configuração hospedada](images/infra-create-14.png)

*Identificador do perfil e configuração hospedada*

### 4. Conecte o Lambda ao AppConfig

No **Lambda**, escolha **Create an Event Function** ou **Create function**. Vamos invocar a função diretamente pelo console.

![A função de eventos dispensa uma URL pública](images/infra-create-15.png)

*A função de eventos dispensa uma URL pública*

Escolha **Author from scratch**, **ModelSwitch**, **Python 3.13** e **x86_64**. Deixe o Lambda criar um novo papel de execução com permissões básicas de logs. Clique em **Create Event Function**.

![Runtime Python da função de catálogo](images/infra-create-16.png)

*Runtime Python da função de catálogo*

Em **Code**, substitua todo o conteúdo de `lambda_function.py` por [este arquivo](code/lambda_function.py) e clique em **Deploy**. Localize `json.load(response)` e `runtime.converse`. A primeira chamada lê a configuração local. A segunda usa o identificador recebido para chamar o modelo. A partir daqui, deixe o código como está.

![A função lê a configuração em cada invocação](images/infra-create-17.png)

*A função lê a configuração em cada invocação*

Role até **Layers → Edit → Add a layer → Specify an ARN**. Cole o ARN abaixo e clique em **Verify**. Essa camada pública pertence à AWS. Se a versão mudar, consulte a [lista por região e arquitetura](https://docs.aws.amazon.com/appconfig/latest/userguide/appconfig-integration-lambda-extensions-versions.html).

```text
arn:aws:lambda:us-east-1:027255383542:layer:AWS-AppConfig-Extension:329
```

![Verifique a extensão regional antes de adicioná-la](images/infra-create-18.png)

*Verifique a extensão regional antes de adicioná-la*

Clique em **Add** e depois em **Save**. Sem a extensão, nenhum processo atende à requisição local do Python.

![Confira a versão da camada e salve](images/infra-create-19.png)

*Confira a versão da camada e salve*

Em **Configuration → General configuration → Edit**, altere **Timeout** de 3 para **30 segundos** e salve. Assim, há tempo para buscar a configuração inicial e gerar a descrição.

![Configure zero minutos e trinta segundos](images/infra-create-20.png)

*Configure zero minutos e trinta segundos*

### 5. Autorize o acesso a um perfil e três modelos

Em **Configuration → Permissions**, abra o link **Role name**. Guarde o nome desse papel para a limpeza.

![Papel de execução associado à função Lambda](images/infra-verify-21.png)

*Papel de execução associado à função Lambda*

No IAM, escolha **Add permissions → Create inline policy → JSON**. Cole [policy.json](code/policy.json). Substitua `ACCOUNT_ID` pelo número de 12 dígitos da sua conta e `APP_ID`, `ENV_ID`, `PROFILE_ID` pelos IDs que você anotou. Mantenha os dois sinais de dois-pontos antes de `foundation-model`.

![A primeira regra permite consultar a configuração e a segunda autoriza a inferência](images/infra-cleanup-39.png)

*A primeira regra permite consultar a configuração e a segunda autoriza a inferência*

Clique em **Next**, dê o nome **ModelSwitchReadInvoke** e escolha **Create policy**. A extensão usa o papel para iniciar uma sessão e obter atualizações. A API Converse exige `bedrock:InvokeModel`.

![Confira os dois serviços no resumo da política](images/infra-verify-22.png)

*Confira os dois serviços no resumo da política*

### 6. Obtenha uma referência com o Micro

Abra **Lambda → ModelSwitch → Test**. Troque o exemplo em **Event JSON** pelo conteúdo de [event.json](code/event.json). Clique em **Test** e expanda **Details**. Você pode executar sem salvar o evento.

![Repita a mesma ficha de produto em todos os testes](images/infra-verify-23.png)

*Repita a mesma ficha de produto em todos os testes*

Procure `amazon.nova-micro-v1:0`. Anote `source`, uma assinatura do arquivo Python. As quebras de linha podem mudar o valor no seu ambiente. O importante é que ele permaneça igual entre os testes.

![Nesta execução, o Micro usou 19 tokens de saída](images/infra-verify-24.png)

*Nesta execução, o Micro usou 19 tokens de saída*

> **Recebeu HTTP 403?** Abra o log da execução. Compare o recurso citado no erro com o ARN da política IAM, caractere por caractere. No nosso teste, dois caracteres extras no ID do perfil causaram esse erro. Aguarde a propagação da mudança antes de tentar novamente.

### 7. Troque de modelo sem publicar código

![Sequência de implantações e configuração rejeitada](architecture/3-pt.png)

*Sequência de implantações e configuração rejeitada*

Começamos com **1** Micro. Vamos passar por **2** Lite e **3** Pro. Depois de testar o validador, vamos **4** restaurar o Micro. Mantenha o Lambda aberto em outra aba.

Em **AppConfig → ModelSwitch → Model → Create version**, substitua o JSON por [lite.json](config/lite.json). Clique em **Create hosted configuration version**.

![Apenas modelId muda para o Lite](images/infra-verify-25.png)

*Apenas modelId muda para o Lite*

Clique em **Start deployment**, escolha a versão **2**, **Development** e **ModelSwitchInstant**. Compare as duas colunas e confirme em **Start deployment**.

![Compare os valores em uso com os propostos](images/infra-verify-26.png)

*Compare os valores em uso com os propostos*

Depois de **Complete**, repita o teste no Lambda. A [extensão](https://docs.aws.amazon.com/appconfig/latest/userguide/appconfig-integration-lambda-extensions-config.html) verifica atualizações nas invocações, com intervalo padrão de 45 segundos. Um ambiente reutilizado pode entregar o valor anterior enquanto atualiza o cache. Se isso ocorrer, aguarde o intervalo e teste novamente.

![O Lite respondeu com a mesma assinatura de código](images/infra-verify-27.png)

*O Lite respondeu com a mesma assinatura de código*

Repita **Create version** com [pro.json](config/pro.json). Confira se `temperature` continua em 0,3 e `maxTokens` em 300.

![Configuração do Nova Pro](images/infra-verify-28.png)

*Configuração do Nova Pro*

Implante a versão **3** no mesmo ambiente. Reutilize o evento após a implantação.

![Revisão da troca do Lite pelo Pro](images/infra-verify-29.png)

*Revisão da troca do Lite pelo Pro*

Durante a atualização, recebemos mais uma resposta do Lite. Se o Pro já aparecer na primeira tentativa, siga em frente.

![A configuração em cache ainda apontava para o Lite](images/infra-verify-31.png)

*A configuração em cache ainda apontava para o Lite*

Confira **Details → Log output** na próxima invocação. Na nossa execução, o Pro omitiu a tampa. Uma descrição mais curta também pode deixar de fora um detalhe útil.

![O log do Pro mostra 39 tokens de entrada e 14 de saída](images/infra-verify-32.png)

*O log do Pro mostra 39 tokens de entrada e 14 de saída*

### 8. Teste o validador e restaure o Micro

Crie a versão **4** com [invalid.json](config/invalid.json). Repare no último campo. O que aconteceria se o modelo pudesse gerar zero tokens?

![Limite de saída propositalmente inválido](images/infra-verify-30.png)

*Limite de saída propositalmente inválido*

Tente **Start deployment** com a versão 4. O console permite armazenar o documento. Na implantação, o validador rejeita o valor com `minimum: 1, found: 0` em `/maxTokens`. Se a implantação passar, confira o validador antes de invocar a função.

Cancele a tentativa que falhou. Abra **Start deployment** novamente e selecione explicitamente a versão hospedada **1**. Confira se a coluna da direita mostra Micro e 300 tokens. Confirme.

![Retorno manual do Pro para o Micro](images/infra-verify-33.png)

*Retorno manual do Pro para o Micro*

Abra **Development → Deployments**. A quarta implantação bem-sucedida aponta para a versão 1 da configuração. Repetimos o exercício para as capturas, então alguns números de implantação podem ser maiores.

![Número da implantação e versão da configuração são independentes](images/infra-verify-34.png)

*Número da implantação e versão da configuração são independentes*

Execute o mesmo teste. A primeira chamada ainda chegou ao Pro enquanto a extensão buscava a mudança.

![Pro durante a atualização do cache](images/infra-verify-35.png)

*Pro durante a atualização do cache*

Repita até o log indicar Micro. Compare `source` com o valor da etapa 6.

![Micro voltou a responder com o mesmo código Python](images/infra-verify-36.png)

*Micro voltou a responder com o mesmo código Python*

### 9. Interprete os resultados

Em **Lambda → Monitor → View CloudWatch logs**, abra o fluxo de logs mais recente em `/aws/lambda/ModelSwitch`. Cole o seu valor de `source` em **Filter events** e pressione Enter.

![Medições filtradas das execuções do laboratório](images/infra-verify-37.png)

*Medições filtradas das execuções do laboratório*

| Modelo | Tokens de entrada | Tokens de saída | Latência do Bedrock |
|---|---:|---:|---:|
| Micro | 39 | 19 | 246 ms |
| Lite | 39 | 21 | 291 ms |
| Pro | 39 | 14 | 394 ms |
| Micro (restaurado) | 39 | 18 | 249 ms |

São chamadas individuais selecionadas em duas rodadas. A latência do Bedrock exclui o restante da execução do Lambda. Para escolher um modelo para a loja, repita com vários produtos e avalie precisão, omissões, latência e custo.

### 10. Exclua os recursos

Em **Lambda → ModelSwitch → Actions → Delete function**, digite `confirm` e clique em **Delete**. Tenha em mãos o nome do papel IAM.

![Confirmação da exclusão da função ModelSwitch](images/infra-cleanup-40.png)

*Confirmação da exclusão da função ModelSwitch*

Em **CloudWatch → Log groups**, abra `/aws/lambda/ModelSwitch` e escolha **Actions → Delete log group**.

![Confirme o nome exato do grupo](images/infra-cleanup-41.png)

*Confirme o nome exato do grupo*

Em **IAM → Roles**, anote o nome completo da política gerada `AWSLambdaBasicExecutionRole-…`. Exclua apenas o papel criado para o laboratório. A política inline sai junto. Em **IAM → Policies**, exclua a política gerenciada pelo cliente que acabou de anotar somente se não houver vínculos nem uso como limite de permissões. Preserve políticas compartilhadas.

Em **AppConfig → ModelSwitch → Environments**, abra **Development** e clique em **Delete**.

![Remova o ambiente antes da aplicação](images/infra-cleanup-42.png)

*Remova o ambiente antes da aplicação*

Abra **Model** e use **Delete version** para as versões 4, 3, 2 e 1. Quando a lista estiver vazia, escolha **Actions → Delete configuration profile**.

![Apague cada versão hospedada, inclusive a rejeitada](images/infra-cleanup-43.png)

*Apague cada versão hospedada, inclusive a rejeitada*

Volte a **ModelSwitch → Delete application**. Confira se a aplicação saiu da lista.

![Aplicação removida](images/infra-cleanup-44.png)

*Aplicação removida*

Por fim, abra **Deployment strategies**. Selecione apenas **ModelSwitchInstant** e clique em **Delete**.

![A estratégia personalizada é independente da aplicação](images/infra-cleanup-45.png)

*A estratégia personalizada é independente da aplicação*

Confira se a estratégia personalizada saiu da lista. A camada pública da AWS e os modelos gerenciados Nova dispensam exclusão.

![As estratégias nativas continuam disponíveis](images/infra-cleanup-46.png)

*As estratégias nativas continuam disponíveis*

## Dicas para o exame

- Se o modelo varia por ambiente, mantenha o identificador fora do código. Confira disponibilidade, compatibilidade com a API e IAM antes de incluir outro modelo.
- O JSON Schema verifica valores. Para retorno automático em produção, planeje uma implantação gradual e configure alarmes do CloudWatch no ambiente.

## Resumo e conclusão

A equipe do catálogo agora pode experimentar outro modelo autorizado implantando uma configuração. A assinatura constante mostra que o arquivo Python permaneceu igual. Já o log revela qual modelo atendeu cada pedido, inclusive durante a atualização do cache.

Vale terminar voltando à descrição da garrafa. O Pro deixou a tampa de fora e, em uma das respostas, o Micro descreveu a tampa como segura. Antes de trocar o modelo de todo o catálogo, defina quais dados precisam aparecer e quais afirmações exigem comprovação.

[AppConfig and Lambda](https://docs.aws.amazon.com/appconfig/latest/userguide/appconfig-integration-lambda-extensions.html) · [Converse](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_Converse.html) · [AWS AppConfig pricing](https://aws.amazon.com/systems-manager/pricing/) · [Amazon Bedrock pricing](https://aws.amazon.com/bedrock/pricing/)
