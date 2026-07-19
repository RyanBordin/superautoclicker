# Superautoclicker

Autoclicker multiplataforma (Linux, macOS e Windows) com interface gráfica em Tkinter e modo de linha de comando, feito em Python + [pynput](https://pynput.readthedocs.io/).

## Funcionalidades

- Intervalo entre cliques configurável em horas/minutos/segundos/milissegundos
- Variação aleatória opcional no intervalo (evita padrão perfeitamente regular)
- Botão do mouse: esquerdo, direito ou meio
- Tipo de clique: simples, duplo ou triplo
- Repetição infinita, por número fixo de cliques e/ou por tempo máximo (segundos)
- Clique na posição atual do cursor, em posição fixa (X, Y) ou em **sequência de vários pontos** (macro), em loop
- Captura de posição com um clique (contagem de 3s para você posicionar o mouse)
- Exibição da posição do cursor em tempo real
- Atalho de teclado global (F1–F12, configurável) para iniciar/parar mesmo sem a janela em foco
- **Perfis salvos**: guarde várias configurações nomeadas e alterne entre elas
- Salva automaticamente a última configuração usada
- **Modo CLI/headless**: roda sem interface gráfica, para scripts e automações

## Requisitos

- Python 3.9+
- Tkinter (só necessário para a interface gráfica; o modo CLI não precisa)
- `pynput`
- No Linux, sessão **X11** (em Wayland puro a maioria dos compositores bloqueia simulação global de cliques — veja a nota no fim do README)

## Instalação

### Linux (qualquer distro)

```bash
./install.sh
```

O script detecta automaticamente `apt`, `dnf`, `pacman`, `zypper` ou `apk`, instala o Tkinter do sistema e o `pynput` via pip. Se seu gerenciador de pacotes não for reconhecido, instale manualmente o pacote Tkinter da sua distro (`python3-tk`, `python3-tkinter`, etc.) e rode:

```bash
python3 -m pip install --user -r requirements.txt
```

### macOS

```bash
brew install python-tk
python3 -m pip install --user -r requirements.txt
```

Na primeira execução, o macOS vai pedir para liberar permissões de **Acessibilidade** (e "Monitoramento de entrada") para o Terminal/Python em *Ajustes do Sistema → Privacidade e Segurança*, já que o controle global de mouse/teclado exige isso.

### Windows

O instalador do Python para Windows já inclui o Tkinter. Só falta o `pynput`:

```powershell
python -m pip install --user -r requirements.txt
```

### Instalar como pacote (opcional, recomendado para usar em outros projetos)

```bash
python3 -m pip install --user -e .
```

Isso registra o comando `autoclicker` no seu PATH e permite importar `autoclicker.core` em outros scripts/projetos Python.

## Uso

### Interface gráfica

Sem instalar o pacote:

```bash
python3 run.py
```

Ou, se instalou com `pip install -e .`:

```bash
autoclicker
```

Passos:

1. Configure o intervalo entre cliques.
2. Escolha o botão do mouse e o tipo de clique.
3. Escolha se quer repetir indefinidamente, um número fixo de vezes e/ou por um tempo máximo em segundos.
4. Escolha o local do clique:
   - **Posição atual do cursor**
   - **Posição fixa** (use "Capturar posição" para pegar as coordenadas atuais após 3 segundos)
   - **Sequência de pontos**: adicione vários pontos com "Adicionar posição atual (3s)" — o autoclicker vai clicar em cada um, em ordem, e repetir o ciclo
5. Opcionalmente, salve a configuração atual como um **perfil** nomeado, para reaproveitar depois.
6. Clique em **Iniciar** ou pressione o atalho global (padrão `F6`) para começar/parar a qualquer momento.

### Modo CLI (headless)

Útil para rodar em scripts, sem abrir janela:

```bash
python3 run.py cli --interval 0.1 --button left --count 50
```

ou, com o pacote instalado:

```bash
autoclicker cli --interval 0.1 --button left --count 50
```

Principais opções (`autoclicker cli --help` mostra todas):

| Opção | Descrição |
|---|---|
| `--profile NOME` | Carrega um perfil salvo pela GUI |
| `--interval SEGUNDOS` | Intervalo entre cliques |
| `--button {left,right,middle}` | Botão do mouse |
| `--clicks {1,2,3}` | Simples, duplo ou triplo |
| `--count N` | Número total de cliques (padrão: infinito, pare com Ctrl+C) |
| `--duration SEGUNDOS` | Duração máxima da execução |
| `--x X --y Y` | Clica sempre numa posição fixa |
| `--sequence X,Y X,Y ...` | Clica em vários pontos em sequência, em loop |
| `--randomize --variation SEGUNDOS` | Ativa variação aleatória no intervalo |
| `--list-profiles` | Lista os perfis salvos e sai |

Exemplo clicando em 3 pontos em loop por 30 segundos:

```bash
autoclicker cli --sequence 100,200 300,400 500,600 --interval 0.2 --duration 30
```

## Perfis e configurações

Tudo fica salvo em `~/.config/autoclicker/`:

- `config.json` — última configuração usada (carregada automaticamente ao abrir)
- `profiles/*.json` — perfis salvos manualmente pela GUI (ou lidos pela CLI com `--profile`)

## Observação sobre Wayland

Em sessões Wayland (Linux), a maioria dos compositores bloqueia a simulação global de cliques por questões de segurança. Se seu ambiente usa Wayland, a alternativa é usar `ydotool` (requer daemon rodando com acesso a `/dev/uinput`), o que exigiria uma camada de clique diferente da usada neste projeto (baseada em `pynput`/X11).

## Licença

Distribuído sob a licença [MIT](LICENSE).
