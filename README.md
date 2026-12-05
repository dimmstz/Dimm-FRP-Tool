# Dimm FRP Tool — Windows

Versão 1.1.0 — utilitário de diagnóstico e encaminhamento para recuperação oficial do Galaxy A12.

## Compatibilidade de hardware
- **SM-A125F / SM-A125M:** Galaxy A12 com MediaTek Helio P35 (MT6765).
- **SM-A127F:** Galaxy A12 Nacho com Exynos 850 (S5E3830 / Mali-G52).

A classificação é indicativa e baseada no modelo e nas propriedades reportadas pelo Android. Se o telefone estiver bloqueado e não permitir ADB autorizado, o aplicativo não consegue ler essas propriedades; confira o modelo na etiqueta/caixa ou em documentação oficial.

## Funções implementadas
- Interface Windows em português.
- Verificação de disponibilidade do ADB e Fastboot.
- Inicialização do servidor ADB.
- Detecção de dispositivos e estado (`device`, `unauthorized`, `offline`).
- Leitura somente de propriedades Android com ADB previamente autorizado.
- Diagnóstico básico de bateria e espaço em `/data`.
- Identificação indicativa de chipset/modelo.
- Exportação de log e relatório JSON.
- Atalhos para recuperação oficial da conta Google e suporte Samsung.

## Limites importantes
Este software não remove, contorna ou desativa FRP. Não executa comandos de apagamento, desbloqueio de bootloader, flash, escrita em partições, exploração de vulnerabilidades nem leitura de dados privados. ADB só funciona se a depuração USB já estiver habilitada e autorizada no próprio telefone. Em aparelhos parados na tela de configuração/FRP, normalmente não haverá autorização ADB.

## Gerar o EXE no GitHub Actions
1. Envie os arquivos deste repositório para `main`.
2. O workflow `Build Windows EXE` inicia automaticamente em cada push na branch `main` ou `master`, e também pode ser iniciado manualmente na aba Actions.
3. Quando terminar com sucesso, baixe o artefato `Dimm-FRP-Tool-Windows` na execução.

O workflow baixa o Android SDK Platform-Tools oficial e empacota o aplicativo com PyInstaller em um EXE Windows.

## Rodar em modo de desenvolvimento (Windows)
Requer Python 3.11+:

```powershell
python -m pip install -r requirements.txt
python app.py
```

## Testes automatizados

```powershell
python -m unittest -v
```
