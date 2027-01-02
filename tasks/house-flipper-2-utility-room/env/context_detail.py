"""Original procedural architectural context; no copied game assets."""
import math
import pybullet as p

def finish_utility_room(room,piece):
    # Outside the reachable service bay: longer architectural return walls,
    # a real-looking electrical conduit, an open laundry cart and a utility cabinet.
    for i,x in enumerate((-1.50,1.50)):
        piece(f'outer_return{i}',(x,-.41,.61),(.021,.30,.66),(.63,.62,.58,1),'painted_wall',False)
        piece(f'outer_skirt{i}',(x*.99,-.38,.022),(.009,.29,.028),(.33,.35,.33,1),None,False)
    piece('distant_fuse_box',(-.47,1.091,.92),(.075,.014,.105),(.46,.51,.51,1),'metal',False)
    piece('fuse_box_door',(-.47,1.071,.92),(.070,.006,.099),(.62,.65,.64,1),'cabinet',False)
    piece('fuse_box_latch',(-.415,1.062,.91),(.010,.005,.014),(.23,.28,.30,1),None,False)
    piece('fuse_conduit',(-.47,1.079,1.115),(.006,.006,.090),(.52,.56,.56,1),'metal',False)
    for j in range(3):
        piece(f'conduit_clamp{j}',(-.47,1.069,1.05+.065*j),(.016,.004,.005),(.25,.28,.30,1),None,False)
    # Tall, inset cabinet in the context, away from any manipulated object.
    piece('storage_tall_body',(.94,.54,.272),(.145,.116,.325),(.44,.50,.43,1),'cabinet',False)
    piece('storage_tall_top',(.94,.54,.603),(.154,.122,.010),(.68,.68,.63,1),'wood',False)
    for j,z in enumerate((.124,.439)):
        piece(f'storage_door{j}',(.94,.420,z),(.131,.009,.142),(.55,.58,.51,1),'cabinet',False)
        piece(f'storage_pull{j}',(1.045,.399,z),(.009,.008,.039),(.26,.32,.33,1),'metal',False)
    # Laundry-cart frame with slatted walls rather than a closed plain box.
    x,y,z=-.94,.54,.18
    piece('cart_lower_shelf',(x,y,.025),(.141,.098,.008),(.44,.47,.45,1),'metal',False)
    for i,dx in enumerate((-.126,.126)):
        for j,dy in enumerate((-.087,.087)):
            piece(f'cart_upright{i}{j}',(x+dx,y+dy,.16),(.007,.007,.135),(.34,.39,.40,1),'metal',False)
    for j in range(5):
        for k,dx in enumerate((-.126,.126)):
            piece(f'cart_side{j}{k}',(x+dx,y,.088+.047*j),(.006,.095,.008),(.42,.46,.46,1),'metal',False)
        for k,dy in enumerate((-.087,.087)):
            piece(f'cart_end{j}{k}',(x,y+dy,.088+.047*j),(.13,.005,.008),(.42,.46,.46,1),'metal',False)
    for i,dx in enumerate((-.099,.099)):
        for j,dy in enumerate((-.068,.068)):
            v=room.call('createVisualShape',p.GEOM_CYLINDER,radius=.031,length=.019,
                 visualFrameOrientation=p.getQuaternionFromEuler((math.pi/2,0,0)),
                 rgbaColor=(.17,.20,.20,1))
            room.call('createMultiBody',0,-1,v,(x+dx,y+dy,-.015))
    piece('cart_folded_neutral_mat',(x-.035,y,.065),(.069,.055,.024),(.70,.70,.63,1),'painted_wall',False)
    # Painted window recess behind existing sash, visible through neutral glazing.
    piece('window_backdrop',(.945,1.089,.951),(.148,.005,.123),(.32,.48,.56,1),'painted_wall',False)
    for i,xx in enumerate((.795,1.095)):
        piece(f'outer_window_frame_v{i}',(xx,1.077,.951),(.011,.012,.133),(.75,.74,.67,1),'wood',False)
    for i,zz in enumerate((.821,1.081)):
        piece(f'outer_window_frame_h{i}',(.945,1.073,zz),(.160,.015,.011),(.75,.74,.67,1),'wood',False)
    piece('outer_window_mullion',(.945,1.065,.951),(.008,.015,.125),(.76,.75,.68,1),'wood',False)
    piece('outer_window_sill',(.945,1.034,.810),(.170,.046,.010),(.69,.68,.61,1),'wood',False)

    # Long-horizon candidate only. Original human-scale room context outside
    # the local robot bay; decorations never provide task scoring or contact.
    piece('worktop_long',(-.92,1.035,.675),(.38,.088,.016),(.55,.46,.33,1),'wood',False)
    piece('base_cabinet_case',(-.92,1.046,.318),(.36,.08,.325),(.49,.52,.47,1),'cabinet',False)
    for i,x in enumerate((-1.13,-.89,-.65)):
        piece(f'base_door_{i}',(x,.956,.32),(.108,.012,.278),(.66,.67,.60,1),'cabinet',False)
        piece(f'base_door_pull_{i}',(x+.078,.940,.38),(.009,.006,.038),(.31,.34,.35,1),'metal',False)
    piece('worktop_back_splash',(-.92,1.096,.756),(.38,.012,.071),(.74,.74,.68,1),'painted_wall',False)
    # Original hand-authored detergent bottle silhouettes and folded cloth.
    for j,(x,color) in enumerate(((-1.13,(.42,.57,.45,1)),(-.98,(.84,.72,.47,1)),(-.86,(.55,.67,.73,1)))):
        vc=room.call('createVisualShape',p.GEOM_CYLINDER,radius=.022,length=.064,rgbaColor=color)
        room.call('createMultiBody',0,-1,vc,(x,1.034,.724))
        cap=room.call('createVisualShape',p.GEOM_CYLINDER,radius=.018,length=.012,rgbaColor=(.24,.27,.28,1))
        room.call('createMultiBody',0,-1,cap,(x,1.034,.761))
    piece('folded_cleaning_cloth',(-.65,1.012,.701),(.071,.037,.009),(.38,.59,.64,1),'painted_wall',False)
    # Exterior elements live behind the window rather than a blank opening.
    for j,z in enumerate((.90,.94,.98)):
        piece(f'window_exterior_horizon_{j}',(.95,1.085,z),(.145,.003,.014),(.35+.035*j,.48+.025*j,.45+.02*j,1),'painted_wall',False)
    piece('window_indoor_ledge',(.94,1.023,.804),(.168,.052,.009),(.74,.71,.65,1),'wood',False)
