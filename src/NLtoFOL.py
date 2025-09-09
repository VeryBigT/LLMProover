def NLtoFOL():
    with open('../input/equations.txt', 'r', encoding='utf-8') as file:
        equations = [line.strip() for line in file]
    return equations