"""Preserve native visible geometry while adding missing physical volume.

An initial physical-volume candidate, not a complete source game day.
Fixed background stock is secured to the shelves (as declared in item 4;
inert background storage fixation is an explicitly undecided object case).
Labels/tape/paint/light are attached surface decoration or optical marks.
"""
import xml.etree.ElementTree as ET


def surface_mark(name):
    # Actual closed SKU surface marks sit on their parent carton. They are
    # under 2 mm apart from the carton collider surface.
    if name.startswith(("sku_mark_","sku_band_","shipping_tape_","receiving_label_",
                        "shelf_label_","shelf_price_card_","shelf_mark_","pack_label_")):
        return True
    if name in {"checkout_mat","scanner_beam","payment_terminal_lcd","checkout_banner",
                "door_window","north_tiles","receiving_banner","shelf_banner"}:
        return True
    if name.startswith("decor_v4_"):
        return any(x in name for x in ("_price_","_packing_tape","_shipping_label","_band")) or name in {
          "decor_v4_terminal_screen","decor_v4_register_ticket_print"}
    return False


def harden_scene(xml):
    root=ET.fromstring(xml)
    world=root.find("worldbody")
    for geom in world.findall('geom'):
        name=geom.get("name","")
        if geom.get("contype")=="0" and geom.get("conaffinity")=="0" and not surface_mark(name):
            geom.set("contype","1")
            geom.set("conaffinity","1")
    return ET.tostring(root,encoding="unicode")
