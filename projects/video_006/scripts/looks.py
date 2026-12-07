# Model sheet for video_006 "Grape Bricks" (Prohibition, 1920s). Everything worn/carried is 2D (chars.py).
from chars import *
V = dict(
    # the bankrupt winemaker: patched shirt, purple-stained apron, braces, flat cap, big moustache
    vint=Look('vint', robe='#c9b48c', trim='#9a8458', belt='#4a3220', robe_len=0.0, collar='shirt', hat='flatcap', hat_col='#5a4a3a',
              beard='mustache', beard_col='#3a2a22', brows='thick', extras=['apron', 'suspenders', 'patch']),
    # Prohibition agents: dark suit, tie, fedora, gold badge
    agent1=Look('agent1', robe='#2b2f3a', trim='#1d2028', belt='#1d2028', robe_len=0.15, collar='suit', hat='fedora', hat_col='#3a3a40',
                extras=['tie', 'badge'], brows='thick'),
    agent2=Look('agent2', robe='#3a3530', trim='#26221e', belt='#26221e', robe_len=0.15, collar='suit', hat='fedora', hat_col='#5a5048',
                beard='mustache', beard_col='#2a2226', extras=['tie', 'badge']),
    # neighbouring farmers: overalls, straw hat / cap
    farmer1=Look('farmer1', robe='#b8452f', trim='#7a2a1a', belt='#3d5a8a', robe_len=0.0, collar='shirt', hat='farmhat', extras=['overalls']),
    farmer2=Look('farmer2', robe='#e2d8b8', trim='#a89a70', belt='#3d5a8a', robe_len=0.0, collar='shirt', hat='flatcap', hat_col='#6a5a3a',
                  beard='mustache', beard_col='#8a6a3a', extras=['overalls']),
    # customers of the 1920s
    cust1=Look('cust1', robe='#7a2a3a', trim='#4a1a24', belt='#4a1a24', robe_len=0.45, collar='shirt', hat='cloche', hat_col='#2f4f6a', hair_col='#2a2226'),
    cust2=Look('cust2', robe='#4a5a3a', trim='#2a3424', belt='#2a3424', robe_len=0.15, collar='suit', hat='flatcap', hat_col='#4a4a4a', extras=['tie']),
    cust3=Look('cust3', robe='#c98a3a', trim='#7a5020', belt='#7a5020', robe_len=0.45, collar='shirt', hat='cloche', hat_col='#7a2a3a', hair_col='#b8823a'),
    cust4=Look('cust4', robe='#3a4a6a', trim='#24304a', belt='#24304a', robe_len=0.15, collar='suit', hat='fedora', hat_col='#6a5a48', beard='mustache', beard_col='#4a3020', extras=['tie']),
)
