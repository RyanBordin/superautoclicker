# Autoclicker

Autoclicker para Linux (X11) com interface gráfica, feito em Python + Tkinter + pynput.

## Funcionalidades

- Intervalo entre cliques configurável em horas/minutos/segundos/milissegundos
- Variação aleatória opcional no intervalo (evita padrão perfeitamente regular)
- Botão do mouse: esquerdo, direito ou meio
- Tipo de clique: simples, duplo ou triplo
- Repetição infinita ou por número fixo de cliques
- Clique na posição atual do cursor ou em posição fixa (X, Y)
- Captura de posição fixa com um clique (contagem de 3s para você posicionar o mouse)
- Exibição da posição do cursor em tempo real
- Atalho de teclado global (F1–F12, configurável) para iniciar/parar mesmo sem a janela em foco
- Salva automaticamente a última configuração usada (`~/.config/autoclicker/config.json`)

## Requisitos

- Sessão **X11** (não funciona em Wayland puro sem ferramentas adicionais como `ydotool`)
- Python 3
- `python3-tkinter` (pacote do sistema)
- `pynput` (via pip)

## Instalação

```bash
./install.sh
```

Isso instala `python3-tkinter` e `python3-pip` via `dnf` (pede sua senha de sudo) e depois instala `pynput` via pip no seu usuário.

## Uso

```bash
python3 autoclicker.py
```

1. Configure o intervalo entre cliques.
2. Escolha o botão do mouse e o tipo de clique.
3. Escolha se quer repetir indefinidamente ou um número fixo de vezes.
4. Escolha se o clique deve seguir o cursor ou uma posição fixa (use "Capturar posição" para pegar as coordenadas atuais após 3 segundos).
5. Clique em **Iniciar** ou pressione o atalho global (padrão `F6`) para começar/parar a qualquer momento.

## Observação sobre Wayland

Em sessões Wayland, a maioria dos compositores bloqueia a simulação global de cliques por questões de segurança. Se seu ambiente migrar para Wayland, a alternativa é usar `ydotool` (requer daemon rodando com acesso a `/dev/uinput`), o que exigiria reescrever a camada de clique deste projeto.
