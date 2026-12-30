# Offline sequence calculations
Two fixed local mathematical operations for abstract toy states and tokens. No external model, network, shell, system commands, tracking, or agent actions. The manifest describes the only supported routes; these are independent of hosted availability. Reproduce using Python standard library and Node:
```
python3 generate.py /tmp/sequence-cases.json
python3 -B verify.py /tmp/sequence-cases.json
node verify.mjs /tmp/sequence-cases.json
printf '%s' '{"states":["red","blue"],"current":"blue","steps":2}' | python3 -B cli.py learn.markov
```
Full finite enumeration is independent of the implementation. Numerical ties and impossible observations have explicit controls. No claims about real-world prediction or individual inference.
