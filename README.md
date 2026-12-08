# SCADA Didático GLP — Monitoramento Virtual

Simulação visual educacional de monitoramento de planta de GLP em Python/Tkinter: diagrama sinóptico clicável com 4 tanques, instrumentação, alarmes e eventos, e gráfico de tendência por tanque/variável. Sem conexão industrial.

## Como rodar

```bash
python3 scada_didatico_glp.py
```

Precisa de ambiente com tela (Tkinter). Clique nas válvulas do diagrama para alterar o estado virtual.

## Correções nesta versão

- **Alarmes não entravam no histórico de eventos:** existia uma variável de controle criada exatamente para isso, mas nunca usada. Agora cada alarme novo é registrado nos eventos, uma vez, quando aparece
- **O compressor não fazia nada no processo:** ligar o compressor só mudava o texto do botão. Agora a pressão dos tanques sobe aos poucos com ele ligado
- O botão Reiniciar agora também limpa o controle de alarmes já registrados

## Estrutura

- `scada_didatico_glp.py` — programa completo (classe `ScadaDemo`)
