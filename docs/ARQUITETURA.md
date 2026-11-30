# Proposta de arquitetura — BancoMov

## 1. Problema e prioridades

O sistema antigo do banco apresenta lentidão em horários de pico, instabilidade e dificuldade de manutenção. A proposta precisa registrar entradas e saídas de valores e informar a posição consolidada do cliente ao longo do tempo. Por envolver dinheiro, a integridade tem prioridade sobre responder rapidamente a qualquer custo. Um saldo aparentemente disponível, mas incorreto, pode causar prejuízo.

A solução foi dividida em uma prova de conceito simples e uma arquitetura de evolução. A primeira permite demonstrar as regras financeiras e a separação de responsabilidades. A segunda explica o que seria necessário para operar em um banco digital de verdade. Não considero o protótipo suficiente para produção.

Premissas para reduzir o escopo: uma moeda (BRL), contas sem cheque especial, valores positivos com até duas casas decimais, horário de registro definido pelo servidor, clientes/contas previamente cadastrados e sem transferências entre contas. Débitos e créditos são lançamentos independentes; uma transferência exigiria uma transação envolvendo as duas contas e regras adicionais. O enunciado não exige cadastro de usuários, Pix ou integração contábil.

## 2. Arquitetura escolhida: monólito modular em camadas

```mermaid
flowchart TB
    U[Operador interno] --> V[Interface web]
    V -->|HTTP JSON| A[main.py: API]
    A --> S[service.py: regras de negócio]
    S --> D[database.py: persistência]
    D --> B[(SQLite)]
```

- Apresentação: a página HTML organiza os dados, o CSS cuida do visual e o JavaScript envia requisições. A interface não decide se um débito pode ser aceito.
- API: recebe solicitações, verifica a chave de acesso, converte os dados e devolve respostas padronizadas.
- Negócio: valida valores, verifica o saldo, impede duplicidade e consolida lançamentos.
- Persistência: abre conexões, define tabelas e índices e confirma ou desfaz transações.

A interface pode ser substituída por um terminal ou por outra aplicação sem reescrever as regras do banco. A separação é intencionalmente simples: `service.py` contém SQL das operações financeiras e `database.py` controla conexões, esquema e transações. Uma futura migração de banco também exigiria adaptar essas consultas e testar as regras; não é apenas trocar uma configuração. Os módulos são pequenos, mas implantados juntos. Não há necessidade de criar um serviço separado para cada tabela.

### Por que não começar com microsserviços?

Microsserviços permitem implantação e dimensionamento independentes, mas acrescentam comunicação de rede, observabilidade distribuída e tratamento de falhas entre serviços. Dividir registro e saldo em serviços com bancos independentes também introduziria o risco de consistência eventual. Para o escopo atual, manter a regra financeira e seu histórico no mesmo banco torna a consistência mais fácil de garantir. Caso o sistema cresça, relatórios e notificações são candidatos a módulos ou serviços separados, sem dividir imediatamente o núcleo financeiro.

## 3. Tecnologias e alternativas

| Decisão | Justificativa | Alternativa e trade-off |
|---|---|---|
| Python | Obrigatório no enunciado; boa legibilidade | Java/C# possuem ecossistemas corporativos sólidos, mas não atendem à exigência de implementação em Python |
| FastAPI | Rotas simples, validação e documentação da API | Flask também seria adequado, mas exigiria validação/documentação adicional; Django oferece recursos de que o protótipo não precisa |
| SQLite e módulo sqlite3 | Banco em arquivo, sem instalação de servidor; SQL explícito | PostgreSQL exige infraestrutura, mas é mais adequado a escritas concorrentes e redundância; escolhido para a proposta de produção |
| SQL direto parametrizado | Poucas consultas e facilita explicar o que ocorre na transação | ORM reduz SQL repetitivo em projetos maiores, mas adicionaria uma camada de abstração aqui |
| HTML, CSS e JavaScript | Interface suficiente para apresentar e testar o sistema | React exigiria ferramentas e etapas de build sem benefício significativo para uma tela simples |
| Histórico de lançamentos | Fonte única do saldo; consulta de posições passadas | Saldo materializado melhora consultas, mas exige atualização atômica e reconciliação |
| Monólito modular | Menos componentes operacionais e transação local | Microsserviços podem oferecer escala independente em troca de complexidade distribuída |

## 4. Modelo de dados

```mermaid
erDiagram
    CLIENTES ||--o{ CONTAS : possui
    CONTAS ||--o{ MOVIMENTACOES : registra
    CLIENTES {
        int id PK
        string nome
    }
    CONTAS {
        int id PK
        int cliente_id FK
    }
    MOVIMENTACOES {
        int id PK
        int conta_id FK
        string tipo
        int centavos
        string registrado_em
        string chave UK
    }
```

A conta não tem uma coluna de saldo nesta versão. O saldo deriva da soma de créditos menos débitos. A posição consolidada é a soma dos saldos de todas as contas do mesmo cliente. A consulta histórica limita os lançamentos à data solicitada (inclusive). A API retorna os últimos 50 lançamentos na posição consultada, mas calcula o saldo usando todos os lançamentos elegíveis.

Dinheiro é convertido com Decimal e armazenado em centavos inteiros, pois float não representa exatamente várias frações decimais. Há limites por lançamento e por conta na demonstração. O banco usa chaves estrangeiras, restrições de tipo/valor, índice por cliente, índice de movimentações por conta e data e chave única por operação.

Não há edição ou exclusão de lançamentos pela API. Uma futura correção deveria ser um lançamento compensatório vinculado ao original, com autorização e trilha de auditoria. O histórico implementado não é um livro contábil de partidas dobradas; em produção seria preciso decidir a integração com a contabilidade e regras de conciliação externa.

Os horários são armazenados em UTC. O timestamp representa o momento de registro dentro da transação, não um timestamp preciso de commit. A solução pressupõe relógio do servidor sincronizado. Retrodatação, mudanças de relógio, ordenação global entre servidores e fechamento contábil exigiriam política de tempo/ordenação mais rigorosa. Não há suporte a criação histórica de contas: as contas fictícias existem desde o início da demonstração.

## 5. Fluxo de registro e consistência

```mermaid
sequenceDiagram
    participant U as Interface
    participant A as API
    participant S as Serviço
    participant B as Banco
    U->>A: Conta, tipo, valor e chave
    A->>A: Verificar acesso e entrada
    A->>S: Registrar movimentação
    S->>B: BEGIN IMMEDIATE
    S->>B: Buscar chave e saldo atual
    alt Operação já registrada com mesmos dados
        B-->>S: Lançamento original
        S-->>A: Resultado anterior
    else Operação válida
        S->>B: Inserir lançamento
        S->>B: COMMIT
        S-->>A: Confirmação
    else Saldo insuficiente ou erro
        S->>B: ROLLBACK
        S-->>A: Falha
    end
    A-->>U: Resposta HTTP
```

O SQLite permite um escritor por vez. O `BEGIN IMMEDIATE` reserva a escrita antes de ler o saldo. Assim, se dois débitos de R$ 80 forem enviados para uma conta com R$ 100, a segunda transação só verifica o saldo após a primeira finalizar. Uma é aceita e a outra é rejeitada. Sem essa coordenação, ambas poderiam enxergar R$ 100 e gastar mais do que o disponível.

A transação oferece atomicidade (tudo ou nada), isolamento (operações concorrentes não leem alterações incompletas), durabilidade após commit nas condições de armazenamento suportadas e consistência por regras/restrições. O modo WAL permite leitura durante escrita e o timeout limita espera por bloqueios. A consulta de saldo e extrato também usa uma transação de leitura para enxergar um mesmo snapshot.

### Idempotência e falhas

Cada intenção de movimentação recebe uma chave única. Se o servidor confirmar a gravação, mas a resposta se perder, a mesma chave pode ser reenviada. O sistema retorna o lançamento já registrado, sem duplicar o saldo. Se a chave for reutilizada para dados diferentes, devolve conflito. A restrição UNIQUE também protege contra duplicidade concorrente.

Se ocorrer falha antes do commit, o rollback descarta a alteração. Se o banco estiver indisponível ou ocupado além do timeout, a API responde 503 e não inventa saldo. A interface mantém a chave da tentativa em memória para reenvio enquanto a página estiver aberta. Fechar/recarregar a página perde essa chave; em produção a identificação da intenção deveria ser durável e associada ao usuário/cliente autenticado, com política de retenção e consulta de status. Um retry com uma chave nova pode duplicar uma operação que já foi confirmada; não se deve fazê-lo em caso de resultado incerto.

## 6. Arquitetura proposta para um ambiente bancário real

O protótipo é local. A arquitetura abaixo é uma proposta, não infraestrutura implantada.

```mermaid
flowchart TB
    U[Operadores e sistemas autorizados] --> G[Gateway / TLS / rate limit]
    G --> L[Balanceador de carga]
    L --> A1[Instância Python A]
    L --> A2[Instância Python B]
    A1 --> P[(PostgreSQL primário)]
    A2 --> P
    P -->|Replicação| R[(Réplica de contingência)]
    P --> B[Backups e WAL arquivado]
    P --> O[Outbox transacional opcional]
    O --> W[Worker de notificações e relatórios]
    A1 --> M[Logs métricas e alertas]
    A2 --> M
    P --> M
```

As instâncias da API não dependem de sessão local e podem ser replicadas atrás de um balanceador. O banco é a fonte de verdade. Ao migrar para PostgreSQL, seria necessário trocar a camada de acesso, criar migrações e alterar o controle de concorrência: bloquear a linha da conta com `SELECT ... FOR UPDATE` antes da validação ou usar atualização condicional atômica e restrições equivalentes. Uma conta quente ainda precisa serializar operações; outras contas podem escrever em paralelo. A chave de idempotência permanece única no banco. Conflitos de serialização/deadlock devem ter tentativas limitadas, com a mesma chave. Esses mecanismos não foram implementados ou testados com PostgreSQL.

Para consultas de saldo atual, o primário deve ser consultado. Uma réplica assíncrona pode estar atrasada e não é adequada a uma leitura que promete a posição mais recente. Réplicas podem atender relatórios que aceitam atraso explicitamente indicado. Em caso de perda da comunicação com o primário, interromperia operações financeiras em vez de aceitar gravações em bancos independentes. O failover requer eleição/fencing para impedir dois primários, verificação de integridade e política de replicação. Replicação síncrona reduz risco de perda de dados confirmados, mas aumenta latência e pode reduzir disponibilidade quando a réplica falha. O nível de garantia é uma decisão de negócio, não uma propriedade automática de ter duas máquinas.

### Alta demanda e evolução do saldo

O índice por conta/data reduz o conjunto de linhas consultadas, mas somar o histórico tem custo crescente. É uma escolha aceitável para a prova de conceito, não uma solução de alto volume. Se medições mostrarem gargalo, manteria um saldo atual materializado na tabela de contas, atualizado na mesma transação do lançamento, e pontos de consolidação para históricos longos. O histórico continua sendo a referência para reconciliação. Um cache não deve autorizar débitos nem substituir a fonte de verdade; pode servir dados não críticos.

Complementos: pool de conexões dimensionado, timeouts, limites de requisições, paginação real do extrato, particionamento após medir volume, autoscaling da API e controle de pressão no banco. Um broker de mensagens não é obrigatório no núcleo. Para notificações ou relatórios assíncronos, uma outbox gravada na mesma transação permite publicar eventos depois do commit; consumidores precisam ser idempotentes. O registro financeiro não depende da disponibilidade do serviço de notificações.

### Cenários e respostas

| Cenário | Protótipo | Evolução proposta |
|---|---|---|
| Duas operações na mesma conta | Serializa escritores no SQLite | Bloqueio por conta no PostgreSQL |
| Resposta perdida após gravação | Reenvio com mesma chave | Chave durável por intenção e consulta de status |
| Banco temporariamente indisponível | HTTP 503, sem inventar dados | Failover controlado, retry limitado e circuit breaker |
| Instância da API falha | Reinício manual, dados persistem | Balanceador retira instância não saudável |
| Aumento brusco de demanda | WAL e índices, limite de um escritor | Escala horizontal da API, pool, rate limit, teste de carga |
| Notificação/relatório indisponível | Não há esses serviços | Processamento isolado por outbox |
| Corrupção ou perda do banco | Sem recuperação automática | Backups, restauração testada e recuperação por ponto no tempo |

## 7. Segurança e proteção de dados

Na implementação: clientes fictícios; uma chave de acesso configurada por variável de ambiente, comparação segura da chave, consultas SQL parametrizadas, validação de valores e limites, mensagens de erro sem detalhes internos e servidor vinculado a localhost nas instruções. Não há senhas armazenadas no banco. A chave é compartilhada e não distingue usuários; ela não atende sozinha ao controle de acesso bancário.

Na evolução: autenticação individual via provedor de identidade, MFA quando adequado, autorização por papel e por conta, menor privilégio, separação entre credenciais de aplicação e administração, TLS em trânsito, criptografia em repouso e backups criptografados. Segredos devem ficar em um gerenciador próprio com rotação; logs não podem registrar chaves, tokens ou dados financeiros desnecessários. A auditoria deve identificar quem iniciou cada operação, quando, qual conta foi afetada e o identificador de correlação, com acesso restrito e trilha protegida contra alterações. Dados reais não devem entrar no repositório público.

A governança também deve definir finalidade de uso, retenção e acesso aos dados pessoais; não alego conformidade regulatória apenas por implementar validação e chave de acesso.

## 8. Operação, recuperação e testes

Indicadores propostos: latência p95 das consultas/escritas, taxa de respostas 5xx, bloqueios e deadlocks, saturação do pool, atraso de replicação, volume de chaves duplicadas e divergências de reconciliação. O objetivo é detectar degradação antes que o cliente veja saldos inconsistentes.

Como ponto de partida para discussão com o banco, não como resultado medido: definir metas de latência e disponibilidade a partir do volume real; negociar RTO (tempo máximo de recuperação) e RPO (perda máxima aceitável de dados). Para lançamentos confirmados, a meta desejável é não perder registros (RPO zero dentro do conjunto de falhas coberto), o que exige redundância e verificação de recuperação. Backups devem ser testados, não apenas gerados. Após failover, reconciliar o histórico com posições materializadas e fontes contábeis antes de normalizar a operação.

Os testes do protótipo cobrem entradas inválidas, saldo insuficiente, histórico, consolidação, persistência, rollback, concorrência, idempotência e respostas HTTP. Antes de produção, executar testes de carga com volume representativo (incluindo contas quentes), injeção de falhas de rede, perda de instância/banco, restauração de backup, autorização, segurança e reconciliação contábil. Não houve benchmark de alta carga neste trabalho.

## 9. Como manter e evoluir a solução

Para modificar uma regra financeira, começar em `service.py` e criar ou ajustar um teste antes de alterar a interface. Mudanças no modelo exigem revisão de `database.py` e, depois que houver dados reais, migrações versionadas; recriar a base não seria aceitável. Mudanças nas rotas devem atualizar o contrato em `API.md` e os testes de integração. Mudanças no front-end ficam na pasta `static/`, sem duplicar as regras de saldo no navegador.

A prioridade de evolução seria: primeiro, validar volume e requisitos de recuperação junto ao banco; depois migrar para PostgreSQL e testar concorrência; em seguida implantar autenticação individual, observabilidade, backups e recuperação; finalmente adicionar balanceamento e escala horizontal após medir os gargalos. Uma passagem para produção depende desses controles e de testes de segurança, carga e recuperação.

## 10. Documentação e conclusão

Para outro desenvolvedor evoluir a solução, considero essenciais o README de execução, modelo de dados, fluxo transacional, contrato da API, decisões e alternativas, cenários de falha, evidências dos testes e limites. Estes documentos ficam junto ao código para serem revisados quando a arquitetura mudar.

A decisão central foi manter o registro financeiro consistente e reduzir a quantidade de componentes nesta fase. A mesma separação de responsabilidades permite evoluir o armazenamento e a infraestrutura depois, quando a demanda e os requisitos reais justificarem o custo. O protótipo demonstra o princípio; a proposta de produção descreve os próximos passos sem afirmar que eles já estão prontos.
