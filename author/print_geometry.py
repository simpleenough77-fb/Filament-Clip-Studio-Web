"""Owner-supplied clip bodies, one STL pair per vendor, and their footprints.

Every body is modelled face down: the front (label) face lies on z = 0 and the legs rise from the back, so clips print flat
on the bed with or without a holder sleeve. Bodies are centred on X/Y. `size` is the body's bounding box (x, y, z) in mm;
`width` is the plate width the label text is fitted to (text gets width - 4 mm). `leg_inner` is the |x| of each leg's inner
face and `sleeve_top` the height of the top of the sleeve plate (both used by the NFC pocket), measured from the shipped
meshes. Each vendor has its own file pair (<stem>.stl, <stem>_sleeve.stl) so one vendor can change without touching another.
`plate` is the thickness of the faceplate (the back of the plate, where an NFC pocket goes) and `bore_z` the height of the
filament bore's axis above the front face (both used by the sleeve support rules and the NFC pocket).
"""
def _p(stem,width,size,leg_inner,sleeve_top,plate=3.6,bore_z=5.5):
    return dict(stem=stem,width=width,size=size,depth=size[2],leg_inner=leg_inner,sleeve_top=sleeve_top,plate=plate,bore_z=bore_z)
# All bodies come from the owner's OpenSCAD clip template (uniform 3 mm faceplate, groove on the 200 mm flange circle,
# 3 mm rounded leg corners, bore axis 5 mm above the face, sleeve plate top 12.5 mm); measured from the shipped meshes.
# Legs are only as tall as their fastener needs, so a sleeve body can be taller than its clip-only body: size z is the taller one.
PROFILES={
    'Bambu Original':_p('bambu',68,(68,33,18.554),28.25,12.5,plate=3.0,bore_z=5.0),
    'MarsWork 1kg':_p('marswork',68,(68,33,18.554),28.25,12.5,plate=3.0,bore_z=5.0),   # same clip as Bambu Lab, own STLs so either can change
    'Cookiecad':_p('cookiecad',62.5,(62.5,33,25.547),24,12.5,plate=3.0,bore_z=5.0),
    'Amolen 1kg':_p('amolen',61.1,(61.1,33,13.496),26,12.5,plate=3.0,bore_z=5.0),
    'Sunlu 1kg':_p('sunlu',68,(68,33,18.352),28.35,12.5,plate=3.0,bore_z=5.0),
    'Jayo 1.1kg':_p('jayo',68,(68,33,18.352),28.35,12.5,plate=3.0,bore_z=5.0),
    'Polymaker 1kg':_p('polymaker',67,(67,45,17.868),28.5,12.5,plate=3.0,bore_z=5.0),
    'Panchroma 1kg':_p('panchroma',67,(67,45,17.868),28.5,12.5,plate=3.0,bore_z=5.0),
    'Inland 1kg':_p('inland',67,(67,45,17.868),28.5,12.5,plate=3.0,bore_z=5.0),
    'Insignia 1kg':_p('insignia',67,(67,45,17.868),28.5,12.5,plate=3.0,bore_z=5.0),   # same cardboard spool as Polymaker; own STLs so either can change
    'Hobby Lobby 1kg':_p('hobby_lobby',70.4,(70.4,33,14.912),27.8,12.5,plate=3.0,bore_z=5.0),   # outer legs latch the flange ledge
    'Protopasta':_p('protopasta',74.4,(74.4,33,13.496),29.5,12.5,plate=3.0,bore_z=5.0),   # cardboard spool: outer legs plus spiked inner legs
    'Protopasta Plastic':_p('protopasta_plastic',65.1,(65.1,37,19.376),27.05,12.5,plate=3.0,bore_z=5.0),   # 4 mm channel legs grip the flange bead
    'Geeetech 1kg':_p('geeetech',54,(54,56.4,16.019),23,12.5,plate=3.0,bore_z=5.0),   # oval buttons
    'Shimmerfil 1kg':_p('shimmerfil',64.4,(64.4,33,17.644),25.2,12.5,plate=3.0,bore_z=5.0),   # outer legs latch the flange ledge (6.7 mm ledge)
    'Creality 1kg':_p('creality',72.4,(72.4,33,13.496),28.2,12.5,plate=3.0,bore_z=5.0),   # outer legs latch the flange ledge
}
def body_code(profile,sleeve=False):
    p=PROFILES[profile]
    return 'import("/author/'+p['stem']+('_sleeve' if sleeve else '')+'.stl");'
def footprint(profile,sleeve=False):
    """(x, y) the clip occupies on the plate. The sleeve version leaves room for the tunnel support blocker."""
    w,h,_=PROFILES[profile]['size']
    # 0.01 mm on either side also contains engraving negative-part extensions.
    return (w+0.01,h+2.5) if sleeve else (w+0.01,h+0.02)
