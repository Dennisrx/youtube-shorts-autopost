# Roteiro e decupagem: "Os Olhos Vermelhos do Cemitério" (relato: Olhos Vermelhos, Angatuba-SP)
FLASH = 1.6
SCENES = [
    dict(id="s01", text="Atrás do carro, dois olhos vermelhos brilhavam. E olhavam direto para o Alexandre.", big={"VERMELHOS"}, tag="[tenso] "),
    dict(id="s02", text="Angatuba, interior paulista. Alexandre, dezoito anos, queria um lugar quieto para namorar.", big=set(), tag=""),
    dict(id="s03", text="Achou um cemitério desativado, sem cerca, sem ninguém.", big={"CEMITÉRIO"}, tag=""),
    dict(id="s04", text="Estacionou entre os túmulos e apagou os faróis.", big=set(), tag=""),
    dict(id="s05", text="Estavam se beijando quando veio o barulho. Duas batidas rápidas, na traseira.", big={"BATIDAS"}, tag=""),
    dict(id="s06", text="Silêncio. E de novo. Toc, toc.", big={"TOC,", "TOC."}, tag=""),
    dict(id="s07", text="Alexandre desceu. A respiração virava fumaça no frio. Olhou em volta… nada.", big={"NADA."}, tag=""),
    dict(id="s08", text="Quando se virou para voltar… viu.", big={"VIU."}, tag="[sussurrando] "),
    dict(id="s09", text="Agachada atrás do carro, uma criatura pequena e pálida. De vez em quando, dava dois pulinhos.", big={"PÁLIDA,"}, tag=""),
    dict(id="s10", text="Ele ficou parado, sem conseguir respirar.", big=set(), tag=""),
    dict(id="s11", text="Então a namorada abaixou o vidro e gritou se estava tudo bem.", big={"GRITOU"}, tag=""),
    dict(id="s12", text="A coisa virou a cabeça. Chiou feito gato e mordeu o ar, com dentinhos pontudos.", big={"CHIOU"}, tag="[tenso] "),
    dict(id="s13", text="Alexandre jogou a namorada para dentro do carro… e a criatura pulou nele.", big={"PULOU"}, tag=""),
    dict(id="s14", text="Mas não bateu. Atravessou o corpo dele, caiu do outro lado e afundou na terra.", big={"ATRAVESSOU"}, tag="[sussurrando] "),
    dict(id="s15", text="Ele trancou tudo e fugiu. A namorada jurou que não viu nem ouviu nada.", big={"NADA."}, tag=""),
    dict(id="s16", text="Já faz cinco anos. Mas toda vez que alguém bate duas vezes no carro… Alexandre não olha para trás.", big={"TRÁS."}, tag=""),
    dict(id="s17", text="Você estacionaria nesse cemitério? Comente.", big={"COMENTE."}, tag=""),
]
TAIL = 2.6
def full_text():
    return " ".join(s["tag"] + s["text"] for s in SCENES)
