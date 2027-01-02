"""Author-created physical card-terminal confirmation for scoped checkout.

Original game source (developer store page) describes separately scanning
merchandise and accepting card/cash payments. A publicly recorded walkthrough
shows confirming checkout with the green approval control. We model one card
method; no real payment processing, no proprietary game asset. A button
command cannot score: the passive slider must physically move in contact with
an empty robot fingertip, then the already scanned receipt is accepted.
"""
import xml.etree.ElementTree as ET

# Front of the original separate scanner/register station. The accepted item
# is left in the existing packing tray before the empty-hand card confirmation.
PAY_APPROACH=(.18,2.232,.945)
PAY_PRESS=(.18,2.287,.945)
BUTTON_JOINT='payment_approval_slide'
BUTTON_GEOM='payment_approval_key'
BUTTON_TRAVEL_M=.014
MIN_TRAVEL_M=.0085
MIN_CONTACT_N=.35
DWELL_S=.064

def add_terminal(xml):
    root=ET.fromstring(xml); world=root.find('worldbody')
    # Shared numerical convergence of identical contact/material model.
    opt=root.find('option');opt.set('cone','elliptic');opt.set('impratio','50');opt.set('noslip_iterations','20')
    def box(parent,name,pos,size,rgba,**attrs):
        n=lambda vals:' '.join(str(v) for v in vals)
        return ET.SubElement(parent,'geom',name=name,type='box',pos=n(pos),size=n(size),rgba=n(rgba),**attrs)
    # Small secured card terminal mounted immediately above the scanner. The
    # opening, sliding key and back wall are physically separate rigid shapes.
    box(world,'payment_terminal_back',(.18,2.338,.945),(.075,.022,.072),(.12,.16,.15,1))
    box(world,'payment_terminal_mount',(.18,2.365,.875),(.048,.043,.04),(.29,.31,.30,1))
    box(world,'payment_terminal_lcd',(.18,2.313,1.0),(.064,.003,.022),(1,1,1,1),material='sign_pay',contype='0',conaffinity='0',group='2')
    box(world,'payment_terminal_left_border',(.104,2.306,.945),(.006,.025,.040),(.21,.25,.23,1))
    box(world,'payment_terminal_right_border',(.256,2.306,.945),(.006,.025,.040),(.21,.25,.23,1))
    b=ET.SubElement(world,'body',name='payment_approval_button',pos='.18 2.289 .945')
    ET.SubElement(b,'joint',name=BUTTON_JOINT,type='slide',axis='0 1 0',limited='true',range=f'0 {BUTTON_TRAVEL_M}',stiffness='160',damping='3.0',springref='0')
    box(b,BUTTON_GEOM,(0,0,0),(.050,.016,.034),(.16,.78,.27,1),mass='.040',friction='.8 .006 .001')
    # No motor is connected to this spring slider; all displacement derives
    # from collision contact on the physical key.
    return ET.tostring(root,encoding='unicode')

class PaymentDetector:
    def __init__(self,sim,fingertip_names,sample_period_s):
        self.sim=sim; self.fingertips={sim.model.geom(n).id for n in fingertip_names if n in sim.geoms.values()}
        if not self.fingertips:raise ValueError("no native fingertip surface found")
        self.geom_id=sim.model.geom(BUTTON_GEOM).id
        self.joint_qadr=sim.model.jnt_qposadr[sim.model.joint(BUTTON_JOINT).id]
        self.count=0;self.period=sample_period_s;self.latched=False
        self.peak=0.;self.force_peak=0.;self.contact_names=set()
    def monitor(self,empty_gripper):
        sim=self.sim;travel=float(sim.data.qpos[self.joint_qadr]);max_force=0.;names=set();force=sim.np.zeros(6)
        for idx,c in enumerate(sim.data.contact):
            one,two=int(c.geom1),int(c.geom2)
            if one==self.geom_id and two in self.fingertips: other=two
            elif two==self.geom_id and one in self.fingertips: other=one
            else:continue
            sim.mj.mj_contactForce(sim.model,sim.data,idx,force)
            f=float(abs(force[0]));max_force=max(max_force,f);names.add(sim.geoms[other])
        pushed=(sim.action=='press' and empty_gripper and max_force>=MIN_CONTACT_N and travel>=MIN_TRAVEL_M)
        if pushed and not self.latched:
            self.count+=1;self.peak=max(self.peak,travel);self.force_peak=max(self.force_peak,max_force);self.contact_names.update(names)
            if self.count*self.period+1e-9>=DWELL_S:
                self.latched=True
                sim.rule.record('card_terminal_pressed',travel_m=round(self.peak,6),normal_contact_n=round(self.force_peak,5),contact_names=sorted(self.contact_names),dwell_s=round(self.count*self.period,4))
                if sim.pack_ready():
                    sim.rule.confirm_payment()
                else:
                    sim.rule.record("payment_blocked_without_packed_support")
        elif not pushed:
            self.count=0;self.peak=0.;self.force_peak=0.;self.contact_names=set()
            if travel<.002:self.latched=False
