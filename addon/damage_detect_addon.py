# =====================================================================
#  DAMAGE DETECT
#  Orthophoto + Normal Map / YOLO Damage Detection / Damage Report
#  -------------------------------------------------------------------
#  This file combines 3 previously separate add-ons into one:
#     1) Orthophoto + Normal Map   (top)
#     2) YOLO Damage Detection     (middle)
#     3) Damage Report             (bottom)
#  Clicking a button shows only that module's panel.
#  Interface language (TR / EN) is selectable from the hub.
# =====================================================================

bl_info = {
    "name": "Damage Detect (Orthophoto + YOLO Damage Detection + Report)",
    "author": "Anonymous (for peer review)",
    "version": (1, 1, 1),
    "blender": (4, 3, 0),
    "location": "View3D > N-Panel > Damage Detect",
    "description": "Unified addon for orthophoto/normal map render, YOLO-based damage detection and damage report generation with TR/EN interface",
    "category": "Render",
}

import bpy
import os
import re
import sys
import json
import time
import math
import gc
from datetime import datetime
from bpy.props import (
    CollectionProperty, StringProperty, IntProperty, PointerProperty,
    BoolProperty, EnumProperty, FloatProperty, FloatVectorProperty,
    IntVectorProperty,
)
from bpy.types import PropertyGroup, UIList, Operator, Panel
import gpu
from gpu_extras.batch import batch_for_shader


# =====================================================================
#  LANGUAGE SUPPORT (TR / EN)
# =====================================================================

HASAR_DISPLAY = {
    'TR': {
        'bitki': 'Bitki',
        'catlak': 'Çatlak',
        'ciceklenme': 'Çiçeklenme',
        'leke': 'Leke',
        'leke_beyaz': 'Beyaz Leke',
        'malzemekaybi': 'Malzeme Kaybı',
        'yosun': 'Yosun',
        'diger': 'Diğer',
    },
    'EN': {
        'bitki': 'Vegetation',
        'catlak': 'Crack',
        'ciceklenme': 'Efflorescence',
        'leke': 'Stain',
        'leke_beyaz': 'White Stain',
        'malzemekaybi': 'Material Loss',
        'yosun': 'Moss',
        'diger': 'Other',
    },
}

TRANSLATIONS = {
    'TR': {
        # Hub / general
        'hub_title':            'Damage Detect',
        'hub_language':         'Arayüz Dili',
        'hub_show_guide':       'Rehber sekmesini göster',
        'mod_ortofoto':         'Ortofoto + Normal Map',
        'mod_yolo':             'YOLO Hasar Tespiti',
        'mod_rapor':            'Hasar Raporu',
        'mod_rehber':           'Rehber',

        # Ortofoto panel
        'orto_panel_title':     'Ortofoto + Normal Map',
        'orto_setup':           '1. SAHNE VE HİZALAMA SETUP',
        'orto_setup_btn':       'Sistem Kameralarını Kur',
        'orto_switch_cam':      'Aktif Kadraja Geç',
        'orto_nav':             '2. AÇI ÖZELLEŞTİRME VE NAVİGASYON',
        'orto_prev':            '◄ Önceki',
        'orto_next':            'Sonraki ►',
        'orto_angle_label':     'Açı Kademesi',
        'orto_frame':           '3. BU AÇIYA ÖZEL KADRAJ VE ÖLÇEK',
        'orto_res':             '4. BU AÇIYA ÖZEL ÇÖZÜNÜRLÜK',
        'orto_outputs':         '5. RENDER EDİLECEK ÇIKTILAR',
        'orto_nm_view':         '6. NORMAL MAP GÖRÜNÜM AYARLARI',
        'orto_global':          '7. GLOBAL RENDER VE GÜNEŞ AYARLARI',
        'orto_render_btn':      'SEÇİLİ ÇIKTILARI RENDER ET',

        # YOLO panel
        'yolo_title':           'YOLO Hasar Tespiti',
        'yolo_model':           '1. Model',
        'yolo_browse_model':    'Model Seç',
        'yolo_load_model':      'Modeli Yükle',
        'yolo_install_ultra':   'Ultralytics Kur',
        'yolo_images':          '2. Resimler (Şeffaflık Korunur)',
        'yolo_add_imgs':        'Resim Ekle',
        'yolo_clear_imgs':      'Listeyi Temizle',
        'yolo_remove_img':      'Kaldır',
        'yolo_mode':            '3. Tespit Modu',
        'yolo_tiled':           'Dilimli Çıkarım (SAHI mantığı)',
        'yolo_tiled_info':      'Aynı renkteki hasarların tutarsız tespitini azaltır',
        'yolo_thresholds':      'Sınıf Bazlı Eşik (opsiyonel)',
        'yolo_thresholds_info1':'Belirli bir sınıf (ör. crack) çok fazla yanlış',
        'yolo_thresholds_info2':'tespit veriyorsa, sadece onun eşiğini yükseltin',
        'yolo_output':          '4. Çıktı Klasörü',
        'yolo_start':           'Tespiti Başlat',
        'yolo_conf':            'Güven Eşiği (Genel)',

        # Rapor panel
        'rap_title':            'YOLO26 HASAR TESPİT - Haritalama',
        'rap_project':          'Proje Bilgileri',
        'rap_proj_name':        'Proje Adı',
        'rap_proj_addr':        'Proje Adresi',
        'rap_building':         'Bina Detaylı Bilgileri:',
        'rap_multiline_info':   '⚠️ Çoklu satır için metni dışarıda (Not Defteri vb.) yazıp yapıştırın',
        'rap_paste':            'Panodan Yapıştır',
        'rap_clear':            'Temizle',
        'rap_date':             'Rapor Tarihi',
        'rap_author':           'Hazırlayan',
        'rap_facades':          'Cephe Tanımları',
        'rap_facade_count':     'Cephe Sayısı',
        'rap_raw_img':          'Ham Görsel:',
        'rap_label_img':        'Etiketli Görsel:',
        'rap_yolo_json':        'YOLO JSON:',
        'rap_depth_map':        'Normal Haritası:',
        'rap_boundary':         'Bina Sınırı',
        'rap_boundary_defined': 'Bina Sınırı',
        'rap_boundary_pts':     'nokta',
        'rap_boundary_none':    'Bina Sınırı: Tanımlanmamış (tüm görüntü)',
        'rap_draw_boundary':    'Sınır Çiz',
        'rap_apply_boundary':   'Sınırı Alan Hesabına Uygula',
        'rap_show_boundary':    'Önizlemede Göster',
        'rap_boundary_warn':    "⚠ 'Uygula' kalıcıdır — önce JSON'ı yedekleyin",
        'rap_author_note':      'Yazar Notu (Bu cepheye özel):',
        'rap_damages':          'Hasarlar',
        'rap_type':             'Tip:',
        'rap_subtype':          'Alt Sınıf:',
        'rap_apply':            'Uygula',
        'rap_note_label':       'Not:',
        'rap_info_conf':        'Güven',
        'rap_info_polygon':     'Poligon',
        'rap_info_box':         'Box',
        'rap_color_palette':    'Hasar Renk Paleti (Anlık Değişir)',
        'rap_default_colors':   'Varsayılan Renklere Dön',
        'rap_map_modes':        'Haritalama Modları (Rapor İçin)',
        'rap_adet_show':        'Hasar Adet Bilgisi Raporda Gösterilsin',
        'rap_adet_types':       'Adet Gösterilecek Tipler:',
        'rap_view_modes':       'Gösterim Modu (Rapor İçin)',
        'rap_view_settings':    'Rapor Görünüm / Sayfalama (Başlangıç Değerleri)',
        'rap_view_info1':       'Rapor açıldığında sağ üstte canlı bir ayar',
        'rap_view_info2':       'paneliyle bunları anında değiştirebilirsiniz',
        'rap_create_html':      'HTML Rapor Oluştur',
        'rap_preview_heat':     'Yoğunluk',
        'rap_preview_depth':    'Normal',
        'rap_preview_stylized': 'Stilize',
        'rap_preview_orig':     'Orijinal',
        'rap_manual_add':       'Manuel Hasar Ekleme / Seçme',
        'rap_select_from_img':  'Görselden Seç',
        'rap_draw_box':         'Box Çiz',
        'rap_draw_poly':        'Poligon Çiz',
        'rap_boundary_box':     'Bina Sınırı',
        'rap_boundary_ok':      'nokta tanımlı',
        'rap_no_image':         'Cephede görsel yok',
        'rap_select_mode':      'Kutu veya Seçim Modu',
        'rap_polygon_mode':     'Poligon Modu',
        'rap_confirm':          'Onayla',
        'rap_cancel':           'İptal',
        'rap_edit_polygon':     'Poligonu Düzenle',
        'rap_heatmap_opacity':  'Yoğunluk Şeffaflığı',
        'rap_stylized_opacity': 'Hasar Dolgu Yoğunluğu',
        'rap_stylized_noise':   'Gürültü Filtresi',
        'rap_stylized_outline': 'Hasar Kontur Kalınlığı',
        'rap_stylized_detail':  'Stilize Detay (taş kenarları)',
        'rap_stylized_line':    'Stilize Çizgi Kalınlığı',
        'rap_show_heat_labels':'Yoğunlukta Etiketleri Göster',
        'rap_show_depth_dmg':   'Normal Haritasında Hasarları Göster',
        'rap_save_manual_json': 'Manuel Hasarları JSON Kaydet',
        'rap_select_none':      'Seçimi Temizle',
        'rap_delete_facade':    'Cepheyi Sil',

        # Hasar tipleri
        'dt_bitki':             'Bitki',
        'dt_catlak':            'Çatlak',
        'dt_ciceklenme':        'Çiçeklenme',
        'dt_leke':              'Leke',
        'dt_leke_beyaz':        'Beyaz Leke',
        'dt_malzemekaybi':      'Malzeme Kaybı',
        'dt_yosun':             'Yosun',
        'dt_diger':             'Diğer',

        # Ortofoto props
        'p_camera_radius':      'Uzaklık (Radius)',
        'p_camera_height':      'Kamera Yükseklik (Z)',
        'p_camera_angle':       'Açı',
        'p_shift_x':            'Kamera Kaydır X (Pan)',
        'p_shift_y':            'Kamera Kaydır Y (Pan)',
        'p_nm_contrast':        'Normal Map Kontrast',
        'p_nm_intensity':       'Normal Map Parlaklık',
        'p_export_orto':        'Normal Ortofoto Render Et',
        'p_export_nm':          'Normal Map Render Et',
        'p_auto_light':         'Otomatik Işık',
        'p_use_ortho':          'Ortografik Kamera',
        'p_ortho_scale':        'Ortografik Ölçek',
        'p_sun_energy':         'Güneş Gücü',
        'p_sun_angle':          'Güneş Açısı',
        'p_sun_height':         'Güneş Yüksekliği',
        'p_sun_rotation':       'Güneş Eğimi',
        'p_angle_step':         'Açı Aralığı',
        'p_render_samples':     'Cycles Örnekleme (Sample)',
        'p_res_x':              'Genişlik (X)',
        'p_res_y':              'Yükseklik (Y)',
        'p_output_folder':      'Çıktı Dizini',
        'p_render_format':      'Kayıt Formatı',
        'p_png':                'PNG (.png Görsel)',
        'p_exr':                'OpenEXR (.exr Metrik Data)',

        # Rehber
        'guide_title':          'Damage Detect — 3 Modüllü İş Akışı',
        'guide_quick':          'Hızlı Kılavuz',
        'guide_hint1':          'İpucu: en üstteki düğmelerin üzerinde biraz',
        'guide_hint2':          'bekleyin — her biri kendi adım sırasını gösterir',
        'guide_flow':           'Alttaki 3 bölümü sırayla açıp uygulayın:',
    },

    'EN': {
        # Hub / general
        'hub_title':            'Damage Detect',
        'hub_language':         'Interface Language',
        'hub_show_guide':       'Show guide tab',
        'mod_ortofoto':         'Orthophoto + Normal Map',
        'mod_yolo':             'YOLO Damage Detection',
        'mod_rapor':            'Damage Report',
        'mod_rehber':           'Guide',

        # Ortofoto panel
        'orto_panel_title':     'Orthophoto + Normal Map',
        'orto_setup':           '1. SCENE AND ALIGNMENT SETUP',
        'orto_setup_btn':       'Set Up System Cameras',
        'orto_switch_cam':      'Switch to Active View',
        'orto_nav':             '2. ANGLE CUSTOMIZATION AND NAVIGATION',
        'orto_prev':            '◄ Previous',
        'orto_next':            'Next ►',
        'orto_angle_label':     'Angle',
        'orto_frame':           '3. FRAMING AND SCALE FOR THIS ANGLE',
        'orto_res':             '4. RESOLUTION FOR THIS ANGLE',
        'orto_outputs':         '5. OUTPUTS TO RENDER',
        'orto_nm_view':         '6. NORMAL MAP VIEW SETTINGS',
        'orto_global':          '7. GLOBAL RENDER AND SUN SETTINGS',
        'orto_render_btn':      'RENDER SELECTED OUTPUTS',

        # YOLO panel
        'yolo_title':           'YOLO Damage Detection',
        'yolo_model':           '1. Model',
        'yolo_browse_model':    'Browse Model',
        'yolo_load_model':      'Load Model',
        'yolo_install_ultra':   'Install Ultralytics',
        'yolo_images':          '2. Images (Transparency Preserved)',
        'yolo_add_imgs':        'Add Images',
        'yolo_clear_imgs':      'Clear List',
        'yolo_remove_img':      'Remove',
        'yolo_mode':            '3. Detection Mode',
        'yolo_tiled':           'Tiled Inference (SAHI logic)',
        'yolo_tiled_info':      'Reduces inconsistent detection of same-colored damage',
        'yolo_thresholds':      'Per-Class Threshold (optional)',
        'yolo_thresholds_info1':'If a specific class (e.g. crack) produces too many',
        'yolo_thresholds_info2':'false positives, raise only its threshold',
        'yolo_output':          '4. Output Folder',
        'yolo_start':           'Start Detection',
        'yolo_conf':            'Confidence Threshold (Global)',

        # Rapor panel
        'rap_title':            'YOLO26 DAMAGE DETECTION - Mapping',
        'rap_project':          'Project Information',
        'rap_proj_name':        'Project Name',
        'rap_proj_addr':        'Project Address',
        'rap_building':         'Detailed Building Information:',
        'rap_multiline_info':   '⚠️ For multi-line text, write externally (Notepad etc.) and paste',
        'rap_paste':            'Paste from Clipboard',
        'rap_clear':            'Clear',
        'rap_date':             'Report Date',
        'rap_author':           'Prepared By',
        'rap_facades':          'Facade Definitions',
        'rap_facade_count':     'Number of Facades',
        'rap_raw_img':          'Raw Image:',
        'rap_label_img':        'Labeled Image:',
        'rap_yolo_json':        'YOLO JSON:',
        'rap_depth_map':        'Normal Map:',
        'rap_boundary':         'Building Boundary',
        'rap_boundary_defined': 'Building Boundary',
        'rap_boundary_pts':     'pts',
        'rap_boundary_none':    'Building Boundary: Undefined (entire image)',
        'rap_draw_boundary':    'Draw Boundary',
        'rap_apply_boundary':   'Apply Boundary to Area Calc.',
        'rap_show_boundary':    'Show in Preview',
        'rap_boundary_warn':    "⚠ 'Apply' is permanent — backup your JSON first",
        'rap_author_note':      'Author Note (Specific to this facade):',
        'rap_damages':          'Damages',
        'rap_type':             'Type:',
        'rap_subtype':          'Subclass:',
        'rap_apply':            'Apply',
        'rap_note_label':       'Note:',
        'rap_info_conf':        'Confidence',
        'rap_info_polygon':     'Polygon',
        'rap_info_box':         'Box',
        'rap_color_palette':    'Damage Color Palette (Live)',
        'rap_default_colors':   'Reset to Default Colors',
        'rap_map_modes':        'Mapping Modes (For Report)',
        'rap_adet_show':        'Show Damage Count in Report',
        'rap_adet_types':       'Types to Count:',
        'rap_view_modes':       'Display Mode (For Report)',
        'rap_view_settings':    'Report View / Pagination (Initial Values)',
        'rap_view_info1':       'When the report opens, use the live panel at',
        'rap_view_info2':       'the top-right to adjust these instantly',
        'rap_create_html':      'Create HTML Report',
        'rap_preview_heat':     'Heatmap',
        'rap_preview_depth':    'Normal',
        'rap_preview_stylized': 'Stylized',
        'rap_preview_orig':     'Original',
        'rap_manual_add':       'Manual Damage Add / Select',
        'rap_select_from_img':  'Select from Image',
        'rap_draw_box':         'Draw Box',
        'rap_draw_poly':        'Draw Polygon',
        'rap_boundary_box':     'Building Boundary',
        'rap_boundary_ok':      'pts defined',
        'rap_no_image':         'No image on facade',
        'rap_select_mode':      'Box or Selection Mode',
        'rap_polygon_mode':     'Polygon Mode',
        'rap_confirm':          'Confirm',
        'rap_cancel':           'Cancel',
        'rap_edit_polygon':     'Edit Polygon',
        'rap_heatmap_opacity':  'Heatmap Opacity',
        'rap_stylized_opacity': 'Damage Fill Strength',
        'rap_stylized_noise':   'Noise Filter',
        'rap_stylized_outline': 'Damage Outline Weight',
        'rap_stylized_detail':  'Stylized Detail (stone edges)',
        'rap_stylized_line':    'Stylized Line Weight',
        'rap_show_heat_labels':'Show Labels on Heatmap',
        'rap_show_depth_dmg':   'Show Damages on Normal Map',
        'rap_save_manual_json': 'Save Manual Damages as JSON',
        'rap_select_none':      'Clear Selection',
        'rap_delete_facade':    'Delete Facade',

        # Damage types
        'dt_bitki':             'Vegetation',
        'dt_catlak':            'Crack',
        'dt_ciceklenme':        'Efflorescence',
        'dt_leke':              'Stain',
        'dt_leke_beyaz':        'White Stain',
        'dt_malzemekaybi':      'Material Loss',
        'dt_yosun':             'Moss',
        'dt_diger':             'Other',

        # Ortofoto props
        'p_camera_radius':      'Distance (Radius)',
        'p_camera_height':      'Camera Height (Z)',
        'p_camera_angle':       'Angle',
        'p_shift_x':            'Camera Shift X (Pan)',
        'p_shift_y':            'Camera Shift Y (Pan)',
        'p_nm_contrast':        'Normal Map Contrast',
        'p_nm_intensity':       'Normal Map Brightness',
        'p_export_orto':        'Render Normal Orthophoto',
        'p_export_nm':          'Render Normal Map',
        'p_auto_light':         'Automatic Light',
        'p_use_ortho':          'Orthographic Camera',
        'p_ortho_scale':        'Orthographic Scale',
        'p_sun_energy':         'Sun Energy',
        'p_sun_angle':          'Sun Angle',
        'p_sun_height':         'Sun Height',
        'p_sun_rotation':       'Sun Rotation',
        'p_angle_step':         'Angle Step',
        'p_render_samples':     'Cycles Samples',
        'p_res_x':              'Width (X)',
        'p_res_y':              'Height (Y)',
        'p_output_folder':      'Output Folder',
        'p_render_format':      'File Format',
        'p_png':                'PNG (.png Image)',
        'p_exr':                'OpenEXR (.exr Metric Data)',

        # Guide
        'guide_title':          'Damage Detect — 3-Module Workflow',
        'guide_quick':          'Quick Guide',
        'guide_hint1':          'Tip: hover over the top buttons for a',
        'guide_hint2':          'moment — each shows its own step order',
        'guide_flow':           'Open and apply the 3 sections below in order:',
    },
}


def t(key, context=None):
    """Central translation function. If context is None, reads scene.dd_dil."""
    if context is None:
        try:
            context = bpy.context
        except Exception:
            return key
    try:
        dil = context.scene.dd_dil
    except Exception:
        dil = 'TR'
    return TRANSLATIONS.get(dil, TRANSLATIONS['TR']).get(key, key)



def _lang(context=None):
    try:
        ctx = context if context is not None else bpy.context
        return ctx.scene.dd_dil
    except Exception:
        return 'TR'


def _m(tr, en, context=None):
    """Arayüz diline göre mesaj seçer (report / etiket)."""
    return en if _lang(context) == 'EN' else tr


TRANSLATIONS['TR'].update({
    'rap_json_this': "Bu Cephenin JSON'unu İndir",
    'rap_json_all': "Tüm Cepheler (ayrı JSON)",
    # ── Hub ipuçları (sekmenin üzerinde bekleyince) ──
    'tip_ORTOFOTO': "Ortofoto + Normal Haritası modülü.\n\nAdımlar:\n"
                    "1) Modeli içe aktarın, adını tam olarak 'Bina' yapın\n"
                    "2) 'Sistem Kameralarını Kur' ile kamera/ışık oluşturun\n"
                    "3) Önceki/Sonraki ile açıları gezin, kadrajı ayarlayın\n"
                    "4) Çıktı klasörü, örnekleme ve formatı seçin\n"
                    "5) 'SEÇİLİ ÇIKTILARI RENDER ET'",
    'tip_YOLO': "YOLO Hasar Tespiti modülü.\n\nAdımlar:\n"
                "1) .pt/.onnx modelini seçin, 'Modeli Yükle'ye basın\n"
                "2) Ortofoto görsellerini listeye ekleyin\n"
                "3) Çıktı klasörünü ve güven eşiğini ayarlayın\n"
                "4) 'Tespiti Başlat' JSON üretir\n"
                "   (JSON, Rapor modülünde yüklenir)",
    'tip_RAPOR': "Hasar Raporu modülü.\n\nAdımlar:\n"
                 "1) Cepheyi seçin; ham görsel, etiketli görsel, YOLO JSON yükleyin\n"
                 "2) Hasar listesini gözden geçirin, tür/alt sınıfı düzenleyin\n"
                 "3) Manuel hasar ekleyin, bina sınırını çizin\n"
                 "4) Proje adı/adres/tarih/hazırlayanı girin\n"
                 "5) Hasar renk paletini düzenleyin\n"
                 "6) 'HTML Rapor Oluştur' — görünüm ayarları açılan HTML'de",
    'tip_REHBER': "Adım adım kullanım rehberi.\n\nHer modül için tam iş akışı,\nkatlanabilir bölümler hâlinde.",
    # ── Genel ──
    'orto_bina_warn': "Sahnede 'Bina' adlı nesne yok!",
    'orto_bina_hint': "Modelinizi Outliner'da 'Bina' olarak yeniden adlandırın.",
    'rap_select_one_mode': "En az bir mod seçin!",
    'rap_template': "Rapor Şablonu",
    'rap_facade_name': "Cephe Adı",
    'rap_facade_heatmap': "Isı Haritası",
    'rap_facade_depth': "Normal Haritası (Çatlak/Aşınma)",
    'rap_facade_stylized': "Stilize Mimari Çizgi",
    'rap_html_note': "Yazı tipi, punto, kenar boşluğu, dil ve sayfalama ayarları açılan HTML dosyasının içindeki panelde.",
    'p_tile_size': "Dilim Boyutu (px)",
    'p_tile_overlap': "Dilim Örtüşmesi",
    'p_max_det': "Dilim Başına Maks. Tespit",
    'lbl_hasar_algi': "Hasar Tespiti",
    # ── Palet ──
    'pal_info': "Renge tıklayıp değiştirin — önizleme ve rapora anında yansır.",
    'pal_create': "Paleti Oluştur",
    'pal_sync': "Türleri Güncelle",
    'pal_add': "Yeni Tür",
    'pal_name': "Görünen Ad",
    'pal_key': "Kod",
    'pal_count': "adet",
    'pal_default_tag': "varsayılan",
    'pal_custom_tag': "özel",
    'pal_new_name': "Yeni hasar türü adı",
    'pal_exists': "Bu tür zaten paletde var.",
    'pal_no_name': "Bir ad girin.",
    'pal_cant_remove_default': "Varsayılan türler silinemez (rengi düzenleyebilirsiniz).",
    'pal_in_use': "Bu tür hasar listesinde kullanılıyor; önce o hasarların türünü değiştirin.",
    'pal_added': "Palete eklendi",
    'pal_removed': "Paletten silindi",
    'pal_synced': "Palet güncellendi",
    # ── Rehber ──
    'qg_1': "1) Model nesnenizi 'Bina' olarak adlandırın",
    'qg_2': "2) Ortofoto: kamerayı kur → render et",
    'qg_3': "3) YOLO: modeli yükle → tespiti çalıştır",
    'qg_4': "4) Rapor: JSON yükle → HTML raporu oluştur",
    'qg_more': "Tüm adımlar için 'Rehber' sekmesine bakın",
    'g_orto_title': "1) Ortofoto + Normal Haritası",
    'g_yolo_title': "2) YOLO Hasar Tespiti",
    'g_rapor_title': "3) Hasar Raporu",
})

TRANSLATIONS['EN'].update({
    'rap_json_this': "Download This Facade's JSON",
    'rap_json_all': "All Facades (separate JSON)",
    'tip_ORTOFOTO': "Orthophoto + Normal Map module.\n\nSteps:\n"
                    "1) Import your model, name it exactly 'Bina'\n"
                    "2) 'Set Up System Cameras' creates camera/light\n"
                    "3) Navigate angles with Previous/Next, set framing\n"
                    "4) Set output folder, samples and format\n"
                    "5) 'RENDER SELECTED OUTPUTS'",
    'tip_YOLO': "YOLO Damage Detection module.\n\nSteps:\n"
                "1) Select a .pt/.onnx model, click 'Load Model'\n"
                "2) Add orthophoto images to the list\n"
                "3) Set output folder and confidence threshold\n"
                "4) 'Start Detection' produces JSON\n"
                "   (the JSON is loaded in the Report module)",
    'tip_RAPOR': "Damage Report module.\n\nSteps:\n"
                 "1) Select a facade; load raw image, labeled image, YOLO JSON\n"
                 "2) Review the damage list, edit type/subclass\n"
                 "3) Add manual damages, draw the building boundary\n"
                 "4) Enter project name/address/date/author\n"
                 "5) Edit the damage color palette\n"
                 "6) 'Create HTML Report' — layout settings are in the opened HTML",
    'tip_REHBER': "Step-by-step usage guide.\n\nFull workflow for each module,\nin collapsible sections.",
    'orto_bina_warn': "No object named 'Bina' in the scene!",
    'orto_bina_hint': "Rename your model to 'Bina' in the Outliner.",
    'rap_select_one_mode': "Select at least one mode!",
    'rap_template': "Report Template",
    'rap_facade_name': "Facade Name",
    'rap_facade_heatmap': "Heatmap",
    'rap_facade_depth': "Normal Map (Crack/Erosion)",
    'rap_facade_stylized': "Stylized Architectural Line",
    'rap_html_note': "Font, size, margins, language and pagination settings are in the panel inside the opened HTML file.",
    'p_tile_size': "Tile Size (px)",
    'p_tile_overlap': "Tile Overlap",
    'p_max_det': "Max Detections per Tile",
    'lbl_hasar_algi': "Damage Detection",
    'pal_info': "Click a color to change it — preview and report update instantly.",
    'pal_create': "Create Palette",
    'pal_sync': "Sync Types",
    'pal_add': "New Type",
    'pal_name': "Display Name",
    'pal_key': "Key",
    'pal_count': "pcs",
    'pal_default_tag': "default",
    'pal_custom_tag': "custom",
    'pal_new_name': "New damage type name",
    'pal_exists': "This type is already in the palette.",
    'pal_no_name': "Enter a name.",
    'pal_cant_remove_default': "Default types cannot be deleted (you can edit their color).",
    'pal_in_use': "This type is used in the damage list; change those damages' type first.",
    'pal_added': "Added to palette",
    'pal_removed': "Removed from palette",
    'pal_synced': "Palette synced",
    'qg_1': "1) Name your model object 'Bina'",
    'qg_2': "2) Orthophoto: set up camera → render",
    'qg_3': "3) YOLO: load model → run detection",
    'qg_4': "4) Report: load JSON → create HTML report",
    'qg_more': "See the 'Guide' tab for all steps",
    'g_orto_title': "1) Orthophoto + Normal Map",
    'g_yolo_title': "2) YOLO Damage Detection",
    'g_rapor_title': "3) Damage Report",
})

# ── Rehber satırları: (TR, EN, ikon) ──
GUIDE_LINES = {
    'ortofoto': [
        ("1. Fotogrametri modelinizi içe aktarın", "1. Import your photogrammetry model", 'IMPORT'),
        ("   (Dosya > İçe Aktar, .obj/.fbx vb.)", "   (File > Import, .obj/.fbx etc.)", None),
        None,
        ("2. Nesne adını TAM olarak 'Bina' yapın", "2. Rename the object EXACTLY to 'Bina'", 'OUTLINER_OB_MESH'),
        ("   (Outliner'da çift tık veya F2; büyük/küçük harf duyarlı)",
         "   (double-click in Outliner or F2; case-sensitive)", None),
        None,
        ("3. Damage Detect > Ortofoto sekmesine gidin", "3. Go to Damage Detect > Orthophoto tab", 'CAMERA_DATA'),
        ("4. 'Sistem Kameralarını Kur' ile kamera/ışık oluşturun",
         "4. 'Set Up System Cameras' to create camera/light", 'ADD'),
        None,
        ("5. Önceki/Sonraki ile açıları gezin", "5. Navigate angles with Previous/Next", 'TRIA_RIGHT'),
        None,
        ("6. Çıktı klasörü, örnekleme, formatı ayarlayın", "6. Set output folder, samples, format", 'SETTINGS'),
        None,
        ("7. 'SEÇİLİ ÇIKTILARI RENDER ET'", "7. 'RENDER SELECTED OUTPUTS'", 'RENDER_STILL'),
    ],
    'yolo': [
        ("1. Damage Detect > YOLO sekmesine gidin", "1. Go to Damage Detect > YOLO tab", 'VIEWZOOM'),
        None,
        ("2. .pt/.onnx modelini seçip 'Modeli Yükle'ye basın", "2. Select .pt/.onnx model, click 'Load Model'", 'TOOL_SETTINGS'),
        ("   (gerekirse 'Ultralytics Kur' çalıştırın)", "   (run 'Install Ultralytics' if needed)", None),
        None,
        ("3. Ortofoto görsellerini listeye ekleyin", "3. Add orthophoto images to list", 'IMAGE_DATA'),
        None,
        ("4. Çıktı klasörünü seçin, eşiği ayarlayın", "4. Select output folder, adjust threshold", 'FILE_FOLDER'),
        None,
        ("5. 'Tespiti Başlat' → JSON üretir", "5. 'Start Detection' → produces JSON", 'RENDER_STILL'),
        None,
        ("   Bu JSON, 3. adımda (Rapor) yüklenir", "   This JSON is loaded in step 3 (Report)", 'INFO'),
    ],
    'rapor': [
        ("1. Damage Detect > Hasar Raporu sekmesine gidin", "1. Go to Damage Detect > Damage Report tab", 'FILE_TEXT'),
        None,
        ("2. 'Cephe Sayısı'nı ayarlayın, cepheyi seçin", "2. Set 'Number of Facades', select facade", 'OUTLINER_OB_GROUP_INSTANCE'),
        None,
        ("3. Ham görsel, etiketli görsel, YOLO JSON", "3. Load Raw Image, Labeled Image, YOLO JSON,", 'FILE_FOLDER'),
        ("   ve (varsa) normal haritasını yükleyin", "   and Normal Map (if available)", None),
        None,
        ("4. Hasar listesi JSON'dan otomatik dolar", "4. Damage list is auto-populated from JSON", 'ERROR'),
        None,
        ("5. Tür/alt sınıfı düzenleyin, manuel hasar ekleyin,", "5. Edit type/subclass, add manual damages,", 'GREASEPENCIL'),
        ("   gerekirse bina sınırını çizin", "   draw building boundary if needed", None),
        None,
        ("6. Hasar renk paletini düzenleyin", "6. Edit the damage color palette", 'COLOR'),
        None,
        ("7. Proje adı/adres/tarihi girin", "7. Enter project name/address/date", 'WORDWRAP_ON'),
        None,
        ("8. 'HTML Rapor Oluştur'a tıklayın", "8. Click 'Create HTML Report'", 'EXPORT'),
        ("   Yazı tipi/punto/kenar boşluğu/dil ayarları HTML içinde",
         "   Font/size/margin/language settings are inside the HTML", 'INFO'),
    ],
}


def _draw_guide_lines(layout, key, context):
    col = layout.column(align=True)
    en = (_lang(context) == 'EN')
    for ln in GUIDE_LINES[key]:
        if ln is None:
            col.separator(factor=0.5)
            continue
        tr, eng, icon = ln
        txt = eng if en else tr
        if icon:
            col.label(text=txt, icon=icon)
        else:
            col.label(text=txt)


# ── Operatör açıklamaları (TR, EN) — "Undocumented operator" yazısını ortadan kaldırır ──
OP_DESC = {
    'render.next_angle': ("Kamerayı bir sonraki açıya döndürür.", "Rotate the camera to the next angle."),
    'render.previous_angle': ("Kamerayı bir önceki açıya döndürür.", "Rotate the camera to the previous angle."),
    'render.switch_to_camera': ("3B görünümü sistem kamerasına geçirir.", "Switch the 3D view to the system camera."),
    'render.execute_master_render': ("İşaretli çıktıları (ortofoto / normal haritası) tüm açılar için render eder.",
                                     "Render the checked outputs (orthophoto / normal map) for all angles."),
    'hasar.install_ultralytics': ("Ultralytics (YOLO) paketini Blender'ın Python'una kurar.",
                                  "Install the Ultralytics (YOLO) package into Blender's Python."),
    'hasar.load_model': ("Seçili YOLO modelini belleğe yükler.", "Load the selected YOLO model into memory."),
    'hasar.browse_model': ("Bir .pt / .onnx model dosyası seçin.", "Choose a .pt / .onnx model file."),
    'hasar.add_images': ("Tespit için ortofoto görselleri ekler.", "Add orthophoto images for detection."),
    'hasar.clear_images': ("Görsel listesini temizler.", "Clear the image list."),
    'hasar.remove_image': ("Bu görseli listeden çıkarır.", "Remove this image from the list."),
    'hasar.browse_output': ("Sonuçların kaydedileceği klasörü seçin.", "Choose the folder for the results."),
    'hasar.run_detection': ("İşaretli görsellerde hasar tespitini çalıştırır ve JSON + etiketli görsel üretir.",
                            "Run damage detection on the checked images and produce JSON + labeled images."),
    'hasar.tip_degistir': ("Seçili hasarın türünü, soldaki listeden seçilen türe çevirir.",
                           "Change the selected damage's type to the one chosen on the left."),
    'hasar.cephe_goruntu_raw_yukle': ("Bu cephe için ham (etiketsiz) görseli seçin.", "Choose the raw (unlabeled) image for this facade."),
    'hasar.cephe_goruntu_yukle': ("Bu cephe için etiketli görseli seçin.", "Choose the labeled image for this facade."),
    'hasar.yolo_json_yukle': ("YOLO tespit JSON'unu yükler ve hasar listesini doldurur.",
                              "Load the YOLO detection JSON and fill the damage list."),
    'hasar.depth_map_yukle': ("Bu cephe için normal haritasını seçin.", "Choose the normal map for this facade."),
    'hasar.hasar_sec': ("Hasarı seçer ve Image Editor'de gösterir.", "Select the damage and show it in the Image Editor."),
    'hasar.ekrandan_sec': ("Görsel üzerinde sol tıkla hasar seçin (ESC ile çık).",
                           "Left-click a damage on the image to select it (ESC to exit)."),
    'hasar.hasar_sil': ("Bu hasarı listeden siler.", "Delete this damage from the list."),
    'hasar.hasar_deselect': ("Hasar seçimini kaldırır.", "Clear the damage selection."),
    'hasar.text_paste_simple': ("Panodaki metni (satır sonlarıyla) alana yapıştırır.", "Paste clipboard text (with line breaks) into the field."),
    'hasar.text_clear_simple': ("Metin alanını temizler.", "Clear the text field."),
    'hasar.renkleri_sifirla': ("Varsayılan türlerin renklerini ve adlarını başlangıç değerine döndürür.",
                               "Reset default types' colors and names to their initial values."),
    'hasar.palet_esitle': ("Paleti varsayılan türler ve hasar listesindeki türlerle eşitler.",
                           "Sync the palette with the default types and the types in the damage list."),
    'hasar.palet_ekle': ("Palete yeni bir hasar türü ekler.", "Add a new damage type to the palette."),
    'hasar.palet_sil': ("Seçili özel türü paletten siler.", "Remove the selected custom type from the palette."),
    'hasar.poligon_duzenle': ("Seçili hasarın poligon köşelerini düzenler.", "Edit the selected damage's polygon vertices."),
    'hasar.bina_siniri_ciz': ("Görsel üzerinde bina sınırını nokta nokta çizin.", "Draw the building boundary point by point on the image."),
    'hasar.bina_siniri_temizle': ("Çizilmiş bina sınırını siler.", "Delete the drawn building boundary."),
    'hasar.sinir_disi_temizle': ("Alan hesabını yalnızca bina sınırı içindeki hasarlarla yapar.",
                                 "Calculate areas using only damages inside the building boundary."),
    'hasar.siniri_goster': ("Bina sınırını önizlemede gösterir.", "Show the building boundary in the preview."),
    'hasar.rapor_olustur': ("Seçili modlarla HTML raporu üretir ve açar. Görünüm ayarları HTML içindedir.",
                            "Generate and open the HTML report with the selected modes. Layout settings are inside the HTML."),
    'hasar.interaktif_manuel_ekle': ("Görsel üzerinde dikdörtgen çizerek manuel hasar ekler.", "Add a manual damage by drawing a box on the image."),
    'hasar.poligon_manuel_ekle': ("Görsel üzerinde poligon çizerek manuel hasar ekler.", "Add a manual damage by drawing a polygon on the image."),
    'hasar.bbox_ozellikleri': ("Çizilen hasarın türünü ve notunu girin.", "Enter the type and note of the drawn damage."),
    'hasar.bbox_onayla': ("Çizimi onaylar.", "Confirm the drawing."),
    'hasar.bbox_iptal': ("Çizimi iptal eder.", "Cancel the drawing."),
    'hasar.cephe_json_indir': ("Cephenin güncel hasar listesini (manuel eklenenler dahil, silinenler hariç) JSON olarak indirir.",
                               "Download the facade's current damage list (manual additions included, deleted ones excluded) as JSON."),
    'hasar.manuel_json_kaydet': ("Manuel eklenen hasarları JSON olarak kaydeder.", "Save the manually added damages as JSON."),
    'hasar.cephe_sil': ("Seçili cepheyi siler.", "Delete the selected facade."),
    'hasar.cephe_tasi': ("Seçili cepheyi listede yukarı/aşağı taşır — rapordaki sıra buna göre olur.",
                         "Move the selected facade up/down — the report follows this order."),
    'dd.show_quick_guide': ("Kısa kullanım özetini açar.", "Open a short usage summary."),
}

_CANLI_ONIZLEME_DESC = {
    'HEATMAP': ("Isı haritası önizlemesini Image Editor'de gösterir.", "Show the heatmap preview in the Image Editor."),
    'DEPTHMAP': ("Normal haritası önizlemesini gösterir.", "Show the normal map preview."),
    'STYLIZED': ("Stilize mimari çizgi önizlemesini gösterir.", "Show the stylized architectural line preview."),
    'ORIGINAL': ("Orijinal görseli gösterir.", "Show the original image."),
}


def _op_description(idname, context, properties):
    en = (_lang(context) == 'EN')
    if idname == 'render.add_preview_camera':
        base = _m(
            "Sahneye sistem kamerasını ve güneş ışığını kurar.\n\n"
            "⚠ Modelinizin adını 'Bina' olarak değiştirmeyi unutmayın!\n"
            "Outliner'da modele çift tıklayın (veya seçip F2'ye basın) ve adı 'Bina' yapın — büyük/küçük harf duyarlıdır.",
            "Create the system camera and sun light in the scene.\n\n"
            "⚠ Don't forget to rename your model to 'Bina'!\n"
            "Double-click the model in the Outliner (or select it and press F2) and name it 'Bina' — it is case-sensitive.",
            context)
        try:
            var = bpy.data.objects.get("Bina") is not None
        except Exception:
            var = True
        if var:
            base += _m("\n\n✓ Sahnede 'Bina' bulundu.", "\n\n✓ 'Bina' found in the scene.", context)
        else:
            base += _m("\n\n✗ Şu an sahnede 'Bina' adlı nesne YOK.", "\n\n✗ There is currently NO object named 'Bina'.", context)
        return base
    if idname == 'hasar.canli_onizleme':
        d = _CANLI_ONIZLEME_DESC.get(getattr(properties, 'mod', ''), None)
        if d:
            return d[1] if en else d[0]
        return _m("Önizleme modunu gösterir.", "Show the preview mode.", context)
    if idname == 'dd.set_module':
        return t('tip_' + str(getattr(properties, 'module', '')), context)
    d = OP_DESC.get(idname)
    if d:
        return d[1] if en else d[0]
    return ""


def _make_description(idname):
    # Blender, description(cls, context, properties) imzasını TAM 3 argüman olarak doğrular
    # (varsayılan argümana izin vermez) — bu yüzden kapanış (closure) kullanılır.
    def description(cls, context, properties):
        try:
            return _op_description(idname, context, properties)
        except Exception:
            return ""
    return classmethod(description)


def _attach_op_description(cls):
    idname = getattr(cls, 'bl_idname', None)
    if not isinstance(idname, str):
        return
    if idname not in OP_DESC and idname not in ('render.add_preview_camera', 'hasar.canli_onizleme', 'dd.set_module'):
        return

    cls.description = _make_description(idname)


def hasar_display(tip, context=None):
    """Convert internal damage code (bitki, catlak ...) to display label."""
    if context is None:
        try:
            context = bpy.context
        except Exception:
            context = None
    try:
        dil = context.scene.dd_dil if context else 'TR'
    except Exception:
        dil = 'TR'
    try:
        it = _palet_item(context.scene.hasar_renkleri, tip) if context else None
        if it is not None and it.ad.strip():
            return it.ad.strip()
    except Exception:
        pass
    return HASAR_DISPLAY.get(dil, HASAR_DISPLAY['TR']).get(
        _norm_tip(tip), tip.replace("_", " ").replace("-", " ").title()
    )


def update_dd_dil(self, context):
    """When language changes, sync report language and redraw all panels."""
    try:
        if hasattr(context.scene, 'hasar_raporu_props'):
            context.scene.hasar_raporu_props.rapor_dili = self.dd_dil
    except Exception:
        pass
    try:
        for area in context.screen.areas:
            area.tag_redraw()
    except Exception:
        pass


# =====================================================================
#  SECTION 1 / 3  —  ORTHOPHOTO + NORMAL MAP
# =====================================================================

saved_camera_angles = {}

# ================= HELPERS AND VRAM CLEANUP =================
def get_preview_camera():
    return bpy.data.objects.get("PreviewCamera")

def get_preview_light():
    return bpy.data.objects.get("PreviewSunLight")

def force_gpu_memory_clear():
    bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    gc.collect()
    if bpy.context.scene.render.engine == 'CYCLES':
        bpy.context.scene.render.engine = 'BLENDER_EEVEE_NEXT'
        bpy.context.scene.render.engine = 'CYCLES'

def enforce_solid_viewport():
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            for space in area.spaces:
                if space.type == 'VIEW_3D':
                    space.shading.type = 'SOLID'

def update_render_settings(self, context):
    props = context.scene.octagon_render_props
    bpy.context.scene.cycles.samples = props.render_samples
    bpy.context.scene.render.resolution_x = props.resolution_x
    bpy.context.scene.render.resolution_y = props.resolution_y

def update_auto_light(self, context):
    update_camera_position(self, context)

def save_current_camera_settings(context):
    global saved_camera_angles
    props = context.scene.octagon_render_props
    current_angle = props.camera_angle
    saved_camera_angles[current_angle] = {
        'radius': props.camera_radius, 'height': props.camera_height,
        'angle': props.camera_angle, 'sun_energy': props.sun_energy,
        'sun_angle': props.sun_angle, 'sun_height': props.sun_height,
        'sun_rotation': props.sun_rotation, 'auto_light': props.auto_light,
        'use_orthographic': props.use_orthographic, 'ortho_scale': props.ortho_scale,
        'resolution_x': props.resolution_x, 'resolution_y': props.resolution_y,
        'camera_shift_x': props.camera_shift_x, 'camera_shift_y': props.camera_shift_y
    }

def load_camera_settings_for_angle(context, target_angle):
    global saved_camera_angles
    props = context.scene.octagon_render_props
    if target_angle in saved_camera_angles:
        s = saved_camera_angles[target_angle]
        props.camera_radius = s['radius']
        props.camera_height = s['height']
        props.camera_angle = s['angle']
        props.sun_energy = s['sun_energy']
        props.sun_angle = s['sun_angle']
        props.sun_height = s['sun_height']
        props.sun_rotation = s['sun_rotation']
        props.auto_light = s.get('auto_light', True)
        props.use_orthographic = s.get('use_orthographic', True)
        props.ortho_scale = s.get('ortho_scale', 25.0)
        props.resolution_x = s.get('resolution_x', 2560)
        props.resolution_y = s.get('resolution_y', 1440)
        props.camera_shift_x = s.get('camera_shift_x', 0.0)
        props.camera_shift_y = s.get('camera_shift_y', 0.0)
    else:
        props.camera_angle = target_angle
        props.camera_shift_x = 0.0
        props.camera_shift_y = 0.0
    context.scene.render.resolution_x = props.resolution_x
    context.scene.render.resolution_y = props.resolution_y

# ================= NORMAL MAP NODE TREE (CONTRAST) =================
def create_contrast_normal_map_nodes(mat, props):
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    geo = nodes.new(type='ShaderNodeNewGeometry')
    geo.location = (-800, 400)

    vec_transform = nodes.new(type='ShaderNodeVectorTransform')
    vec_transform.convert_from = 'WORLD'
    vec_transform.convert_to = 'CAMERA'
    vec_transform.location = (-600, 400)
    links.new(geo.outputs['Normal'], vec_transform.inputs['Vector'])

    multiply = nodes.new(type='ShaderNodeVectorMath')
    multiply.operation = 'MULTIPLY'
    multiply.inputs[1].default_value = (0.5, 0.5, 0.5)
    multiply.location = (-400, 400)
    links.new(vec_transform.outputs['Vector'], multiply.inputs[0])

    add = nodes.new(type='ShaderNodeVectorMath')
    add.operation = 'ADD'
    add.inputs[1].default_value = (0.5, 0.5, 0.5)
    add.location = (-200, 400)
    links.new(multiply.outputs[0], add.inputs[0])

    bright_contrast = nodes.new(type='ShaderNodeBrightContrast')
    bright_contrast.inputs[1].default_value = 0.0
    bright_contrast.inputs[2].default_value = props.normal_map_contrast - 1.0
    bright_contrast.location = (0, 400)
    links.new(add.outputs[0], bright_contrast.inputs[0])

    emission = nodes.new(type='ShaderNodeEmission')
    emission.inputs[1].default_value = props.normal_map_intensity
    emission.location = (200, 400)
    links.new(bright_contrast.outputs[0], emission.inputs['Color'])

    output = nodes.new(type='ShaderNodeOutputMaterial')
    output.location = (400, 400)
    links.new(emission.outputs['Emission'], output.inputs['Surface'])

def update_camera_position(self, context):
    preview_camera = get_preview_camera()
    preview_light = get_preview_light()
    if not preview_camera: return

    props = context.scene.octagon_render_props
    angle = math.radians(props.camera_angle)
    x = props.camera_radius * math.cos(angle)
    y = props.camera_radius * math.sin(angle)

    preview_camera.location = (x, y, props.camera_height)
    preview_camera.rotation_euler = (math.radians(90), 0, angle + math.radians(90))
    preview_camera.data.shift_x = props.camera_shift_x
    preview_camera.data.shift_y = props.camera_shift_y

    if props.use_orthographic:
        preview_camera.data.type = 'ORTHO'
        preview_camera.data.ortho_scale = props.ortho_scale
    else:
        preview_camera.data.type = 'PERSP'

    if preview_light:
        if props.auto_light:
            light_distance = 5.0
            light_x = x - light_distance * math.cos(angle)
            light_y = y - light_distance * math.sin(angle)
            light_z = props.camera_height + 5
            preview_light.location = (light_x, light_y, light_z)
            preview_light.rotation_euler = preview_camera.rotation_euler
            preview_light.data.energy = props.sun_energy
        else:
            light_angle = math.radians(props.sun_angle)
            light_x = 50 * math.cos(light_angle)
            light_y = 50 * math.sin(light_angle)
            preview_light.location = (light_x, light_y, props.sun_height)
            preview_light.rotation_euler = (math.radians(props.sun_rotation), 0, light_angle)
            preview_light.data.energy = props.sun_energy

# ================= OPERATORS =================
class RENDER_OT_add_preview_camera(bpy.types.Operator):
    bl_idname = "render.add_preview_camera"
    bl_label = "Add Camera"
    def execute(self, context):
        if get_preview_camera(): bpy.data.objects.remove(get_preview_camera(), do_unlink=True)
        if not bpy.data.objects.get("Bina"):
            self.report({'ERROR'}, _m("Sahnede 'Bina' adlı nesne bulunamadı! Modelinizin adını 'Bina' yapın.", "Object named 'Bina' not found in scene! Rename your model to 'Bina'."))
            return {'CANCELLED'}

        cam_data = bpy.data.cameras.new("PreviewCamera")
        cam_obj = bpy.data.objects.new("PreviewCamera", cam_data)
        bpy.context.scene.collection.objects.link(cam_obj)

        if not get_preview_light():
            light_data = bpy.data.lights.new("PreviewSunLight", type='SUN')
            light_obj = bpy.data.objects.new("PreviewSunLight", light_data)
            bpy.context.scene.collection.objects.link(light_obj)

        context.scene.octagon_render_props.current_angle_index = 0
        update_camera_position(self, context)
        save_current_camera_settings(context)
        return {'FINISHED'}

class RENDER_OT_next_angle(bpy.types.Operator):
    bl_idname = "render.next_angle"
    bl_label = "Next Angle"
    def execute(self, context):
        if not get_preview_camera(): return {'CANCELLED'}
        props = context.scene.octagon_render_props
        save_current_camera_settings(context)
        total = int(360 / props.angle_step) if props.angle_step > 0 else 1
        props.current_angle_index = (props.current_angle_index + 1) % total
        target_angle = props.current_angle_index * props.angle_step
        load_camera_settings_for_angle(context, target_angle)
        update_camera_position(self, context)
        return {'FINISHED'}

class RENDER_OT_previous_angle(bpy.types.Operator):
    bl_idname = "render.previous_angle"
    bl_label = "Previous Angle"
    def execute(self, context):
        if not get_preview_camera(): return {'CANCELLED'}
        props = context.scene.octagon_render_props
        save_current_camera_settings(context)
        total = int(360 / props.angle_step) if props.angle_step > 0 else 1
        props.current_angle_index = (props.current_angle_index - 1) % total
        target_angle = props.current_angle_index * props.angle_step
        load_camera_settings_for_angle(context, target_angle)
        update_camera_position(self, context)
        return {'FINISHED'}

class RENDER_OT_switch_to_camera(bpy.types.Operator):
    bl_idname = "render.switch_to_camera"
    bl_label = "Camera View"
    def execute(self, context):
        cam = get_preview_camera()
        if not cam: return {'CANCELLED'}
        context.scene.camera = cam
        for area in bpy.context.screen.areas:
            if area.type == 'VIEW_3D':
                for space in area.spaces:
                    if space.type == 'VIEW_3D': space.region_3d.view_perspective = 'CAMERA'
        return {'FINISHED'}

class RENDER_OT_execute_master_render(bpy.types.Operator):
    bl_idname = "render.execute_master_render"
    bl_label = "Render Selected Outputs"

    def execute(self, context):
        props = context.scene.octagon_render_props
        obj = bpy.data.objects.get("Bina")
        if not obj:
            self.report({'ERROR'}, _m("'Bina' nesnesi bulunamadı!", "Object 'Bina' not found!"))
            return {'CANCELLED'}

        if not props.export_normal_ortofoto and not props.export_normal_map:
            self.report({'WARNING'}, _m("Çıktı seçilmedi! En az birini işaretleyin.", "No output selected! Check at least one."))
            return {'CANCELLED'}

        enforce_solid_viewport()
        save_current_camera_settings(context)

        orig_mats_info = []
        for slot in obj.material_slots:
            if slot.material:
                orig_mats_info.append({'mat': slot.material, 'fake': slot.material.use_fake_user})
                slot.material.use_fake_user = True
            else:
                orig_mats_info.append({'mat': None, 'fake': False})

        base_dir = bpy.path.abspath(props.output_folder)
        if props.export_normal_ortofoto:
            os.makedirs(os.path.join(base_dir, "normal_ortofoto"), exist_ok=True)
        if props.export_normal_map:
            os.makedirs(os.path.join(base_dir, "normal_map"), exist_ok=True)

        cam_data = bpy.data.cameras.new("MasterRenderCam")
        cam_obj = bpy.data.objects.new("MasterRenderCam", cam_data)
        bpy.context.scene.collection.objects.link(cam_obj)
        bpy.context.scene.camera = cam_obj
        cam_data.type = 'ORTHO'

        ext = ".exr" if props.render_format == 'OPEN_EXR' else ".png"
        steps = int(360 / props.angle_step) if props.angle_step > 0 else 1

        mat_normal = None
        if props.export_normal_map:
            mat_normal = bpy.data.materials.new("Dynamic_Normal_Mat")
            mat_normal.use_fake_user = True
            create_contrast_normal_map_nodes(mat_normal, props)

        preview_light = get_preview_light()
        if not preview_light:
            self.report({'ERROR'}, _m("Önizleme ışığı bulunamadı! Önce kamerayı kurun.", "Preview light not found! Add camera first."))
            return {'CANCELLED'}

        bpy.context.scene.render.use_persistent_data = False
        bpy.context.scene.render.use_lock_interface = True

        try:
            for i in range(steps):
                force_gpu_memory_clear()
                angle = i * props.angle_step
                settings = saved_camera_angles.get(angle, {
                    'radius': props.camera_radius, 'height': props.camera_height,
                    'ortho_scale': props.ortho_scale, 'resolution_x': props.resolution_x,
                    'resolution_y': props.resolution_y, 'camera_shift_x': props.camera_shift_x,
                    'camera_shift_y': props.camera_shift_y,
                    'auto_light': props.auto_light, 'sun_energy': props.sun_energy,
                    'sun_angle': props.sun_angle, 'sun_height': props.sun_height,
                    'sun_rotation': props.sun_rotation
                })

                bpy.context.scene.render.resolution_x = settings['resolution_x']
                bpy.context.scene.render.resolution_y = settings['resolution_y']

                rad = math.radians(angle)
                cam_obj.location = (settings['radius'] * math.cos(rad), settings['radius'] * math.sin(rad), settings['height'])
                cam_obj.rotation_euler = (math.radians(90), 0, rad + math.radians(90))
                cam_data.ortho_scale = settings['ortho_scale']
                cam_data.shift_x = settings['camera_shift_x']
                cam_data.shift_y = settings['camera_shift_y']
                angle_int = int(angle)

                auto_light = settings.get('auto_light', props.auto_light)
                sun_energy = settings.get('sun_energy', props.sun_energy)
                sun_angle = settings.get('sun_angle', props.sun_angle)
                sun_height = settings.get('sun_height', props.sun_height)
                sun_rotation = settings.get('sun_rotation', props.sun_rotation)

                if auto_light:
                    light_distance = 5.0
                    light_x = cam_obj.location.x - light_distance * math.cos(rad)
                    light_y = cam_obj.location.y - light_distance * math.sin(rad)
                    light_z = cam_obj.location.z + 5
                    preview_light.location = (light_x, light_y, light_z)
                    preview_light.rotation_euler = cam_obj.rotation_euler
                else:
                    light_angle = math.radians(sun_angle)
                    light_x = 50 * math.cos(light_angle)
                    light_y = 50 * math.sin(light_angle)
                    preview_light.location = (light_x, light_y, sun_height)
                    preview_light.rotation_euler = (math.radians(sun_rotation), 0, light_angle)

                preview_light.data.energy = sun_energy

                bpy.context.scene.render.image_settings.file_format = props.render_format
                if props.render_format == 'OPEN_EXR':
                    bpy.context.scene.render.image_settings.color_depth = '32'

                if props.export_normal_ortofoto:
                    bpy.context.scene.cycles.samples = props.render_samples
                    for j, slot in enumerate(obj.material_slots):
                        if j < len(orig_mats_info): slot.material = orig_mats_info[j]['mat']
                    bpy.context.scene.render.filepath = os.path.join(base_dir, "normal_ortofoto", f"ortofoto_{angle_int:03d}°{ext}")
                    bpy.ops.render.render(write_still=True)

                if props.export_normal_map:
                    for slot in obj.material_slots:
                        slot.material = None
                    force_gpu_memory_clear()

                    bpy.context.scene.cycles.samples = 1
                    bpy.context.view_layer.material_override = mat_normal
                    bpy.context.scene.render.filepath = os.path.join(base_dir, "normal_map", f"normal_{angle_int:03d}°{ext}")
                    bpy.ops.render.render(write_still=True)

                    bpy.context.view_layer.material_override = None

        finally:
            bpy.context.scene.render.use_lock_interface = False
            bpy.context.view_layer.material_override = None
            bpy.context.scene.cycles.samples = props.render_samples

            for j, slot in enumerate(obj.material_slots):
                if j < len(orig_mats_info):
                    mat = orig_mats_info[j]['mat']
                    slot.material = mat
                    if mat:
                        mat.use_fake_user = orig_mats_info[j]['fake']

            if cam_obj:
                try: bpy.data.objects.remove(cam_obj, do_unlink=True)
                except: pass
            if mat_normal:
                try:
                    mat_normal.use_fake_user = False
                    bpy.data.materials.remove(mat_normal)
                except: pass

            force_gpu_memory_clear()

        rendered_items = []
        if props.export_normal_ortofoto: rendered_items.append(_m("Normal Ortofoto", "Normal Orthophoto"))
        if props.export_normal_map: rendered_items.append(_m("Normal Haritası", "Normal Map"))
        self.report({'INFO'}, _m(f"Render tamamlandı! Üretilenler: {', '.join(rendered_items)}",
                                 f"Render complete! Produced: {', '.join(rendered_items)}"))
        return {'FINISHED'}

# ================= PROPERTY GROUP =================
class OctagonRenderProperties(bpy.types.PropertyGroup):
    current_angle_index: bpy.props.IntProperty(default=0, min=0)
    camera_radius: bpy.props.FloatProperty(name="Distance (Radius)", default=35.0, min=5.0, max=100.0, update=update_camera_position)
    camera_height: bpy.props.FloatProperty(name="Camera Height (Z)", default=3.0, min=-50.0, max=50.0, update=update_camera_position)
    camera_angle: bpy.props.FloatProperty(name="Angle", default=0.0, min=0.0, max=360.0, update=update_camera_position)
    camera_shift_x: bpy.props.FloatProperty(name="Camera Shift X", default=0.0, update=update_camera_position)
    camera_shift_y: bpy.props.FloatProperty(name="Camera Shift Y", default=0.0, update=update_camera_position)

    normal_map_contrast: bpy.props.FloatProperty(name="Normal Map Contrast", default=2.0, min=1.0, max=5.0)
    normal_map_intensity: bpy.props.FloatProperty(name="Normal Map Intensity", default=1.5, min=0.5, max=3.0)

    export_normal_ortofoto: bpy.props.BoolProperty(name="Render Normal Orthophoto", default=True)
    export_normal_map: bpy.props.BoolProperty(name="Render Normal Map", default=True)

    auto_light: bpy.props.BoolProperty(name="Automatic Light", default=True, update=update_auto_light)
    use_orthographic: bpy.props.BoolProperty(name="Orthographic Camera", default=True, update=update_camera_position)
    ortho_scale: bpy.props.FloatProperty(name="Orthographic Scale", default=25.0, min=1.0, max=100.0, update=update_camera_position)

    sun_energy: bpy.props.FloatProperty(name="Sun Energy", default=2.0, min=0.1, max=10.0, update=update_camera_position)
    sun_angle: bpy.props.FloatProperty(name="Sun Angle", default=45.0, min=0.0, max=360.0, update=update_camera_position)
    sun_height: bpy.props.FloatProperty(name="Sun Height", default=50.0, min=10.0, max=100.0, update=update_camera_position)
    sun_rotation: bpy.props.FloatProperty(name="Sun Rotation", default=-45.0, min=-90.0, max=0.0, update=update_camera_position)

    angle_step: bpy.props.FloatProperty(name="Angle Step", default=45.0, min=1.0, max=360.0)
    render_samples: bpy.props.IntProperty(name="Cycles Samples", default=128, min=1)

    resolution_x: bpy.props.IntProperty(name="Width (X)", default=2560, min=320, update=update_render_settings)
    resolution_y: bpy.props.IntProperty(name="Height (Y)", default=1440, min=320, update=update_render_settings)

    output_folder: bpy.props.StringProperty(name="Output Folder", default="//renders", subtype='DIR_PATH')
    render_format: bpy.props.EnumProperty(
        name="File Format",
        items=[('PNG', "PNG (.png Image)", ""), ('OPEN_EXR', "OpenEXR (.exr Metric Data)", "")],
        default='PNG'
    )

# ================= PANEL =================
class VIEW3D_PT_octagon_render_panel(bpy.types.Panel):
    bl_label = ""
    bl_idname = "VIEW3D_PT_octagon_render_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Damage Detect"
    bl_order = 1

    @classmethod
    def poll(cls, context):
        return context.scene.dd_active_module == 'ORTOFOTO'

    def draw_header(self, context):
        self.layout.label(text=t('mod_ortofoto', context))

    def draw(self, context):
        layout = self.layout
        props = context.scene.octagon_render_props

        box = layout.box()
        box.label(text=t('orto_setup', context), icon='CAMERA_DATA')
        if not bpy.data.objects.get("Bina"):
            warn = box.column(align=True)
            warn.alert = True
            warn.label(text=t('orto_bina_warn', context), icon='ERROR')
            warn.label(text=t('orto_bina_hint', context))
        box.operator("render.add_preview_camera", text=t('orto_setup_btn', context), icon='ADD')
        box.operator("render.switch_to_camera", text=t('orto_switch_cam', context), icon='VIEWZOOM')

        box = layout.box()
        box.label(text=t('orto_nav', context), icon='DRIVER_ROTATIONAL_DIFFERENCE')
        total_angles = int(360 / props.angle_step) if props.angle_step > 0 else 1
        box.label(text=f"{t('orto_angle_label', context)}: {props.current_angle_index + 1}/{total_angles} ({props.camera_angle:.1f}°)")
        row = box.row(align=True)
        row.operator("render.previous_angle", text=t('orto_prev', context), icon='TRIA_LEFT')
        row.operator("render.next_angle", text=t('orto_next', context), icon='TRIA_RIGHT')

        box = layout.box()
        box.label(text=t('orto_frame', context), icon='ORIENTATION_VIEW')
        box.prop(props, "use_orthographic", text=t('p_use_ortho', context))
        if props.use_orthographic:
            box.prop(props, "ortho_scale", text=t('p_ortho_scale', context), slider=True)
        box.prop(props, "camera_radius", text=t('p_camera_radius', context), slider=True)
        box.prop(props, "camera_height", text=t('p_camera_height', context), slider=True)
        box.prop(props, "camera_angle", text=t('p_camera_angle', context), slider=True)
        row = box.row(align=True)
        row.prop(props, "camera_shift_x", text=t('p_shift_x', context))
        row.prop(props, "camera_shift_y", text=t('p_shift_y', context))

        box = layout.box()
        box.label(text=t('orto_res', context), icon='RENDER_STILL')
        row = box.row()
        row.prop(props, "resolution_x", text=t('p_res_x', context))
        row.prop(props, "resolution_y", text=t('p_res_y', context))

        box = layout.box()
        box.label(text=t('orto_outputs', context), icon='RENDERLAYERS')
        box.prop(props, "export_normal_ortofoto", text=t('p_export_orto', context))
        box.prop(props, "export_normal_map", text=t('p_export_nm', context))

        box = layout.box()
        box.label(text=t('orto_nm_view', context), icon='SHADING_TEXTURE')
        box.prop(props, "normal_map_contrast", text=t('p_nm_contrast', context), slider=True)
        box.prop(props, "normal_map_intensity", text=t('p_nm_intensity', context), slider=True)

        box = layout.box()
        box.label(text=t('orto_global', context), icon='SETTINGS')
        box.prop(props, "angle_step", text=t('p_angle_step', context))
        box.prop(props, "render_samples", text=t('p_render_samples', context))
        box.prop(props, "render_format", text=t('p_render_format', context))
        box.prop(props, "output_folder", text=t('p_output_folder', context))

        box.separator()
        box.prop(props, "auto_light", text="🌞 " + t('p_auto_light', context))
        if props.auto_light:
            box.prop(props, "sun_energy", text=t('p_sun_energy', context))
        else:
            box.prop(props, "sun_energy", text=t('p_sun_energy', context))
            box.prop(props, "sun_angle", text=t('p_sun_angle', context))
            box.prop(props, "sun_height", text=t('p_sun_height', context))
            box.prop(props, "sun_rotation", text=t('p_sun_rotation', context))

        layout.separator()
        row = layout.row()
        row.scale_y = 2.0
        row.operator("render.execute_master_render", text=t('orto_render_btn', context), icon='RENDER_STILL')


# =====================================================================
#  SECTION 2 / 3  —  YOLO DAMAGE DETECTION
# =====================================================================

def _apply_mocks():
    from unittest.mock import MagicMock

    dynamo_mods = [
        'torch._dynamo', 'torch._dynamo.convert_frame', 'torch._dynamo.eval_frame',
        'torch._dynamo.resume_execution', 'torch._dynamo.trace_rules',
        'torch._dynamo.utils', 'torch._dynamo.symbolic_convert',
    ]
    for mod in dynamo_mods:
        if mod not in sys.modules: sys.modules[mod] = MagicMock()

    tv_mods = [
        'torchvision', 'torchvision._meta_registrations', 'torchvision.datasets',
        'torchvision.io', 'torchvision.models', 'torchvision.models.convnext',
        'torchvision.ops', 'torchvision.ops.misc', 'torchvision.ops.poolers',
        'torchvision.ops.roi_align', 'torchvision.transforms', 'torchvision.utils',
    ]
    for mod in tv_mods:
        if mod not in sys.modules: sys.modules[mod] = MagicMock()

    try: import numpy
    except Exception: pass

    mpl_mods = [
        'matplotlib', 'matplotlib.pyplot', 'matplotlib.figure', 'matplotlib.axes',
        'matplotlib.patches', 'matplotlib.colors', 'matplotlib.rcsetup',
        'matplotlib.cm', 'matplotlib.image',
    ]
    for mod in mpl_mods:
        if mod not in sys.modules: sys.modules[mod] = MagicMock()

    for mod in ['scipy', 'scipy.ndimage']:
        if mod not in sys.modules: sys.modules[mod] = MagicMock()

def get_blender_python():
    return sys.executable

def ensure_ultralytics():
    _apply_mocks()
    try:
        import ultralytics
        return True, _m("Ultralytics zaten kurulu.", "Ultralytics already installed.")
    except ImportError:
        import subprocess
        result = subprocess.run(
            [get_blender_python(), "-m", "pip", "install", "ultralytics", "--user", "--no-deps"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        deps = ["opencv-python", "pillow", "pyyaml", "requests",
                "tqdm", "psutil", "py-cpuinfo", "ultralytics-thop"]
        subprocess.run(
            [get_blender_python(), "-m", "pip", "install"] + deps + ["--user", "--no-deps"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        if result.returncode == 0:
            return True, _m("Ultralytics kuruldu.", "Ultralytics installed.")
        else:
            return False, result.stderr.decode("utf-8", errors="ignore")[:500]

def load_yolo_model(pt_path):
    _apply_mocks()
    from ultralytics import YOLO
    return YOLO(pt_path)

CLASS_COLORS = [
    (0, 0, 220),
    (0, 180, 0),
    (220, 120, 0),
    (180, 0, 180),
    (0, 200, 200),
    (200, 200, 0),
]

def _pil_to_tensor(image_path, stride=32):
    import torch
    import numpy as np
    from PIL import Image as PILImage

    pil_orig = PILImage.open(image_path)
    has_alpha = pil_orig.mode in ('RGBA', 'LA', 'PA')

    pil_img_rgba = pil_orig.convert("RGBA")
    img_array = np.array(pil_img_rgba)

    if has_alpha:
        invalid_mask = img_array[:, :, 3] < 128
    else:
        invalid_mask = (img_array[:, :, 0] <= 5) & (img_array[:, :, 1] <= 5) & (img_array[:, :, 2] <= 5)

    img_array[invalid_mask, :3] = 0
    img_array[invalid_mask, 3] = 0

    pil_img_rgb = PILImage.fromarray(img_array[:, :, :3], 'RGB')

    w, h = pil_img_rgb.size
    new_w = (w // stride) * stride
    new_h = (h // stride) * stride

    pil_img_resized = pil_img_rgb.resize((new_w, new_h), PILImage.BILINEAR)

    pixels = list(pil_img_resized.getdata())
    flat = [v for px in pixels for v in px]
    t_tensor = torch.tensor(flat, dtype=torch.float32).reshape(new_h, new_w, 3)
    t_tensor = t_tensor / 255.0
    t_tensor = t_tensor.permute(2, 0, 1).unsqueeze(0)

    bgra_matrix = np.array(pil_img_rgba)[:, :, [2, 1, 0, 3]].copy()

    return t_tensor, w, h, bgra_matrix, invalid_mask

def run_inference_on_image(model, image_path, conf_threshold=0.25, class_thresholds=None, max_det=300):
    import numpy as np
    import cv2

    class_thresholds = class_thresholds or {}
    pass_conf = min([conf_threshold] + list(class_thresholds.values())) if class_thresholds else conf_threshold
    pass_conf = max(pass_conf, 0.001)

    tensor, orig_w, orig_h, img_bgra, invalid_mask = _pil_to_tensor(image_path)

    results = model(tensor, conf=pass_conf, max_det=max_det, verbose=False)
    result = results[0]

    detections = []
    overlay = np.zeros_like(img_bgra, dtype=np.uint8)

    if result.boxes is not None:
        boxes = result.boxes
        masks = result.masks if hasattr(result, 'masks') else None

        for idx in range(len(boxes)):
            box = boxes[idx]
            conf = float(box.conf[0])
            cls_id = int(box.cls[0])
            cls_name = model.names.get(cls_id, str(cls_id))

            gerekli_esik = class_thresholds.get(cls_name, conf_threshold)
            if conf < gerekli_esik:
                continue

            b, g, r = CLASS_COLORS[cls_id % len(CLASS_COLORS)]

            x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
            scale_x = orig_w / tensor.shape[3]
            scale_y = orig_h / tensor.shape[2]
            rx1, ry1 = int(x1 * scale_x), int(y1 * scale_y)
            rx2, ry2 = int(x2 * scale_x), int(y2 * scale_y)

            polygon_points = []

            if masks is not None and idx < len(masks.data):
                try:
                    mask_tensor = masks.data[idx].detach().cpu().numpy()
                    mask_tensor = np.squeeze(mask_tensor)
                    clean_mask = np.ascontiguousarray(mask_tensor, dtype=np.float32)

                    mask_resized = cv2.resize(clean_mask, (orig_w, orig_h), interpolation=cv2.INTER_NEAREST)
                    binary_mask = mask_resized > 0.5

                    binary_mask[invalid_mask] = False

                    if not np.any(binary_mask):
                        continue

                    overlay[binary_mask] = (b, g, r, 150)

                    mask_uint8 = (binary_mask * 255).astype(np.uint8)
                    contours, _ = cv2.findContours(mask_uint8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                    if contours:
                        main_contour = max(contours, key=cv2.contourArea)
                        epsilon = 0.005 * cv2.arcLength(main_contour, True)
                        approx = cv2.approxPolyDP(main_contour, epsilon, True)
                        polygon_points = approx.reshape(-1, 2).tolist()

                        cv2.drawContours(img_bgra, [main_contour], -1, (b, g, r, 255), 1)

                except Exception as e:
                    print(f"Mask processing error: {e}")
                    continue

            if masks is not None and not polygon_points:
                continue

            detections.append({
                'class_id': cls_id,
                'class_name': cls_name,
                'confidence': round(conf, 4),
                'bbox': [rx1, ry1, rx2, ry2],
                'mask_points': polygon_points
            })

            label_x, label_y = rx1, max(ry1 - 10, 10)
            if polygon_points:
                label_y = max(min([p[1] for p in polygon_points]) - 5, 10)
                label_x = min([p[0] for p in polygon_points])

            label = f"{cls_name} {conf:.2f}"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.4, 1)

            cv2.rectangle(img_bgra, (label_x, label_y - th - 4), (label_x + tw + 4, label_y), (b, g, r, 255), -1)
            cv2.putText(img_bgra, label, (label_x + 2, label_y - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255, 255), 1, cv2.LINE_AA)

    mask_indices = overlay[:, :, 3] > 0
    img_bgra[mask_indices] = cv2.addWeighted(img_bgra[mask_indices], 0.5, overlay[mask_indices], 0.5, 0)

    img_bgra[invalid_mask] = (0, 0, 0, 0)

    return detections, img_bgra, (orig_w, orig_h)


def _iou(box_a, box_b):
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0, ix2 - ix1), max(0, iy2 - iy1)
    inter = iw * ih
    area_a = max(0, ax2 - ax1) * max(0, ay2 - ay1)
    area_b = max(0, bx2 - bx1) * max(0, by2 - by1)
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def _overlap_skoru(box_a, box_b):
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0, ix2 - ix1), max(0, iy2 - iy1)
    inter = iw * ih
    area_a = max(0, ax2 - ax1) * max(0, ay2 - ay1)
    area_b = max(0, bx2 - bx1) * max(0, by2 - by1)
    union = area_a + area_b - inter
    iou = inter / union if union > 0 else 0.0
    smaller = min(area_a, area_b)
    ios = inter / smaller if smaller > 0 else 0.0
    return max(iou, ios)


def _tile_starts(total, tile_size, overlap):
    if total <= tile_size:
        return [0]
    step = max(1, tile_size * (1 - overlap))
    last_start = total - tile_size
    n_tiles = max(2, math.ceil(last_start / step) + 1)
    starts = sorted(set(round(i * last_start / (n_tiles - 1)) for i in range(n_tiles)))
    return starts


def _merge_tiled_detections(detections, iou_threshold=0.5):
    detections = sorted(detections, key=lambda d: d['confidence'], reverse=True)
    kept = []
    for det in detections:
        duplicate = False
        for k in kept:
            if k['class_name'] == det['class_name'] and _overlap_skoru(k['bbox'], det['bbox']) > iou_threshold:
                duplicate = True
                break
        if not duplicate:
            kept.append(det)
    return kept


def run_inference_on_image_tiled(model, image_path, conf_threshold=0.25, tile_size=1024, overlap=0.2,
                                  stride=32, class_thresholds=None, max_det=100):
    import torch
    import numpy as np
    import cv2
    from PIL import Image as PILImage

    class_thresholds = class_thresholds or {}
    pass_conf = min([conf_threshold] + list(class_thresholds.values())) if class_thresholds else conf_threshold
    pass_conf = max(pass_conf, 0.001)

    pil_orig = PILImage.open(image_path)
    has_alpha = pil_orig.mode in ('RGBA', 'LA', 'PA')
    pil_img_rgba = pil_orig.convert("RGBA")
    img_array = np.array(pil_img_rgba)

    if has_alpha:
        invalid_mask = img_array[:, :, 3] < 128
    else:
        invalid_mask = (img_array[:, :, 0] <= 5) & (img_array[:, :, 1] <= 5) & (img_array[:, :, 2] <= 5)

    img_array[invalid_mask, :3] = 0
    img_array[invalid_mask, 3] = 0

    orig_h, orig_w = img_array.shape[:2]
    img_bgra = img_array[:, :, [2, 1, 0, 3]].copy()
    overlay = np.zeros_like(img_bgra, dtype=np.uint8)

    xs = _tile_starts(orig_w, tile_size, overlap)
    ys = _tile_starts(orig_h, tile_size, overlap)

    all_detections = []

    for ty in ys:
        for tx in xs:
            tx2 = min(tx + tile_size, orig_w)
            ty2 = min(ty + tile_size, orig_h)
            tile_w, tile_h = tx2 - tx, ty2 - ty
            if tile_w < 16 or tile_h < 16:
                continue

            tile_rgb = img_array[ty:ty2, tx:tx2, :3]
            tile_invalid = invalid_mask[ty:ty2, tx:tx2]

            new_w = max(stride, (tile_w // stride) * stride)
            new_h = max(stride, (tile_h // stride) * stride)
            tile_pil = PILImage.fromarray(tile_rgb, 'RGB').resize((new_w, new_h), PILImage.BILINEAR)

            pixels = list(tile_pil.getdata())
            flat = [v for px in pixels for v in px]
            tensor = torch.tensor(flat, dtype=torch.float32).reshape(new_h, new_w, 3)
            tensor = tensor / 255.0
            tensor = tensor.permute(2, 0, 1).unsqueeze(0)

            results = model(tensor, conf=pass_conf, max_det=max_det, verbose=False)
            result = results[0]
            if result.boxes is None:
                continue

            boxes = result.boxes
            masks = result.masks if hasattr(result, 'masks') else None
            scale_x = tile_w / new_w
            scale_y = tile_h / new_h

            for idx in range(len(boxes)):
                box = boxes[idx]
                conf = float(box.conf[0])
                cls_id = int(box.cls[0])
                cls_name = model.names.get(cls_id, str(cls_id))

                gerekli_esik = class_thresholds.get(cls_name, conf_threshold)
                if conf < gerekli_esik:
                    continue

                b, g, r = CLASS_COLORS[cls_id % len(CLASS_COLORS)]

                x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                lx1, ly1 = int(x1 * scale_x), int(y1 * scale_y)
                lx2, ly2 = int(x2 * scale_x), int(y2 * scale_y)

                gx1, gy1 = lx1 + tx, ly1 + ty
                gx2, gy2 = lx2 + tx, ly2 + ty

                polygon_points = []
                if masks is not None and idx < len(masks.data):
                    try:
                        mask_tensor = masks.data[idx].detach().cpu().numpy()
                        mask_tensor = np.squeeze(mask_tensor)
                        clean_mask = np.ascontiguousarray(mask_tensor, dtype=np.float32)
                        mask_resized = cv2.resize(clean_mask, (tile_w, tile_h), interpolation=cv2.INTER_NEAREST)
                        binary_mask = mask_resized > 0.5
                        binary_mask[tile_invalid] = False
                        if not np.any(binary_mask):
                            continue

                        overlay[ty:ty + tile_h, tx:tx + tile_w][binary_mask] = (b, g, r, 150)

                        mask_uint8 = (binary_mask * 255).astype(np.uint8)
                        contours, _ = cv2.findContours(mask_uint8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                        if contours:
                            main_contour = max(contours, key=cv2.contourArea)
                            epsilon = 0.005 * cv2.arcLength(main_contour, True)
                            approx = cv2.approxPolyDP(main_contour, epsilon, True)
                            local_pts = approx.reshape(-1, 2)
                            polygon_points = (local_pts + [tx, ty]).tolist()
                    except Exception as e:
                        print(f"[Tiled] Mask processing error: {e}")
                        continue

                if masks is not None and not polygon_points:
                    continue

                all_detections.append({
                    'class_id': cls_id,
                    'class_name': cls_name,
                    'confidence': round(conf, 4),
                    'bbox': [gx1, gy1, gx2, gy2],
                    'mask_points': polygon_points,
                })

    merged = _merge_tiled_detections(all_detections, iou_threshold=0.5)

    for det in merged:
        cls_id = det['class_id']
        b, g, r = CLASS_COLORS[cls_id % len(CLASS_COLORS)]
        gx1, gy1, gx2, gy2 = det['bbox']
        label_x, label_y = gx1, max(gy1 - 10, 10)
        pts = det['mask_points']
        if pts:
            label_y = max(min(p[1] for p in pts) - 5, 10)
            label_x = min(p[0] for p in pts)
            contour = np.array(pts, dtype=np.int32).reshape(-1, 1, 2)
            cv2.drawContours(img_bgra, [contour], -1, (b, g, r, 255), 1)
        label = f"{det['class_name']} {det['confidence']:.2f}"
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.4, 1)
        cv2.rectangle(img_bgra, (label_x, label_y - th - 4), (label_x + tw + 4, label_y), (b, g, r, 255), -1)
        cv2.putText(img_bgra, label, (label_x + 2, label_y - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255, 255), 1, cv2.LINE_AA)

    mask_indices = overlay[:, :, 3] > 0
    img_bgra[mask_indices] = cv2.addWeighted(img_bgra[mask_indices], 0.5, overlay[mask_indices], 0.5, 0)
    img_bgra[invalid_mask] = (0, 0, 0, 0)

    return merged, img_bgra, (orig_w, orig_h)


class HASAR_ImageItem(PropertyGroup):
    path: StringProperty(name="Path")
    name: StringProperty(name="Name")
    selected: BoolProperty(name="Selected", default=True)

class SinifEsikItem(PropertyGroup):
    sinif_adi: StringProperty(name="Class")
    esik: FloatProperty(name="Threshold", default=0.25, min=0.0, max=1.0)

class HasarTespitProperties(PropertyGroup):
    model_path: StringProperty(name="Model Path", subtype='FILE_PATH')
    model_loaded: BoolProperty(default=False)
    model_status: StringProperty(default="Model not loaded")
    model_classes: StringProperty(default="")
    image_list: CollectionProperty(type=HASAR_ImageItem)
    image_list_index: bpy.props.IntProperty(default=0)
    output_dir: StringProperty(name="Output Folder", subtype='DIR_PATH')
    conf_threshold: FloatProperty(name="Confidence Threshold (Global)", default=0.25, min=0.01, max=1.0, step=1)
    last_result: StringProperty(default="")
    use_tiled_inference: BoolProperty(
        name="Tiled Inference (SAHI logic)",
        default=False,
        description="Divide large orthophoto into overlapping tiles and process separately."
    )
    tile_size: IntProperty(
        name="Tile Size (px)", default=1024, min=256, max=4096, step=64,
    )
    tile_overlap: FloatProperty(
        name="Tile Overlap", default=0.2, min=0.0, max=0.5,
    )
    max_det: IntProperty(
        name="Max Detections (Per Tile)", default=100, min=10, max=300,
    )
    sinif_esikleri: CollectionProperty(type=SinifEsikItem)
    sinif_esik_index: IntProperty(default=0)

class HASAR_OT_install_ultralytics(Operator):
    bl_idname = "hasar.install_ultralytics"
    bl_label = "Install Ultralytics"
    def execute(self, context):
        ok, msg = ensure_ultralytics()
        self.report({'INFO'} if ok else {'ERROR'}, msg)
        return {'FINISHED'}

class HASAR_OT_load_model(Operator):
    bl_idname = "hasar.load_model"
    bl_label = "Load Model"
    def execute(self, context):
        props = context.scene.hasar_props
        pt_path = bpy.path.abspath(props.model_path)
        if not pt_path or not os.path.isfile(pt_path):
            self.report({'ERROR'}, _m("Geçerli bir .pt dosyası seçin!", "Select a valid .pt file!"))
            return {'CANCELLED'}
        try:
            model = load_yolo_model(pt_path)
            bpy.types.Scene._hasar_model_cache = model
            bpy.types.Scene._hasar_model_path = pt_path
            props.model_loaded = True
            props.model_status = f"✓ Loaded: {os.path.basename(pt_path)}"
            props.model_classes = ", ".join(model.names.values())

            eski_esikler = {e.sinif_adi: e.esik for e in props.sinif_esikleri}
            props.sinif_esikleri.clear()
            for cls_name in model.names.values():
                yeni = props.sinif_esikleri.add()
                yeni.sinif_adi = cls_name
                yeni.esik = eski_esikler.get(cls_name, props.conf_threshold)

            self.report({'INFO'}, _m("Model yüklendi.", "Model loaded."))
        except Exception as e:
            import traceback; traceback.print_exc()
            props.model_loaded = False
            props.model_status = f"✗ Error: {str(e)[:80]}"
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}
        return {'FINISHED'}

class HASAR_OT_browse_model(Operator):
    bl_idname = "hasar.browse_model"
    bl_label = "Browse Model"
    filepath: StringProperty(subtype='FILE_PATH')
    filter_glob: StringProperty(default="*.pt;*.onnx", options={'HIDDEN'})
    def execute(self, context):
        context.scene.hasar_props.model_path = self.filepath
        return {'FINISHED'}
    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

class HASAR_OT_add_images(Operator):
    bl_idname = "hasar.add_images"
    bl_label = "Add Images"
    files: CollectionProperty(type=bpy.types.OperatorFileListElement)
    directory: StringProperty(subtype='DIR_PATH')
    filter_glob: StringProperty(default="*.png;*.jpg;*.jpeg", options={'HIDDEN'})
    def execute(self, context):
        props = context.scene.hasar_props
        existing = {item.path for item in props.image_list}
        for f in self.files:
            full_path = os.path.join(self.directory, f.name)
            if full_path not in existing:
                item = props.image_list.add()
                item.path = full_path
                item.name = f.name
                item.selected = True
        return {'FINISHED'}
    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

class HASAR_OT_clear_images(Operator):
    bl_idname = "hasar.clear_images"
    bl_label = "Clear List"
    def execute(self, context):
        context.scene.hasar_props.image_list.clear()
        return {'FINISHED'}

class HASAR_OT_remove_image(Operator):
    bl_idname = "hasar.remove_image"
    bl_label = "Remove"
    index: bpy.props.IntProperty()
    def execute(self, context):
        props = context.scene.hasar_props
        if 0 <= self.index < len(props.image_list):
            props.image_list.remove(self.index)
        return {'FINISHED'}

class HASAR_OT_browse_output(Operator):
    bl_idname = "hasar.browse_output"
    bl_label = "Browse Folder"
    directory: StringProperty(subtype='DIR_PATH')
    def execute(self, context):
        context.scene.hasar_props.output_dir = self.directory
        return {'FINISHED'}
    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

class HASAR_OT_run_detection(Operator):
    bl_idname = "hasar.run_detection"
    bl_label = "Start Detection"

    def execute(self, context):
        import cv2
        props = context.scene.hasar_props
        model = getattr(bpy.types.Scene, '_hasar_model_cache', None)
        if model is None: return {'CANCELLED'}
        out_dir = bpy.path.abspath(props.output_dir)
        if not out_dir: return {'CANCELLED'}
        os.makedirs(out_dir, exist_ok=True)
        images = [item for item in props.image_list if item.selected]

        class_thresholds = {e.sinif_adi: e.esik for e in props.sinif_esikleri if e.sinif_adi}

        all_results = []
        processed = 0

        for item in images:
            try:
                if props.use_tiled_inference:
                    detections, img_bgra, (w, h) = run_inference_on_image_tiled(
                        model, item.path, props.conf_threshold,
                        tile_size=props.tile_size, overlap=props.tile_overlap,
                        class_thresholds=class_thresholds, max_det=props.max_det,
                    )
                else:
                    detections, img_bgra, (w, h) = run_inference_on_image(
                        model, item.path, props.conf_threshold,
                        class_thresholds=class_thresholds,
                    )
                base = os.path.splitext(item.name)[0]

                out_path = os.path.join(out_dir, f"{base}_hasar.png")
                cv2.imwrite(out_path, img_bgra)

                img_result = {
                    'dosya': item.name,
                    'tespit_sayisi': len(detections),
                    'tespitler': detections,
                }
                all_results.append(img_result)
                with open(os.path.join(out_dir, f"{base}_hasar.json"), 'w', encoding='utf-8') as f:
                    json.dump(img_result, f, ensure_ascii=False, indent=2)
                processed += 1
            except Exception as e:
                # Hatanın NEREDE olduğu görünsün: tam traceback konsola, kısa konum bilgisi
                # (dosya:satır fonksiyon → kod) kullanıcıya gösterilen mesaja eklenir.
                import traceback
                traceback.print_exc()
                konum = ""
                try:
                    fr = traceback.extract_tb(e.__traceback__)[-1]
                    konum = f"  [{os.path.basename(fr.filename)}:{fr.lineno} in {fr.name}() → {(fr.line or '').strip()[:70]}]"
                except Exception:
                    pass
                self.report({'WARNING'}, _m(f"Hata ({item.name}): {e}{konum}", f"Error ({item.name}): {e}{konum}"))

        props.last_result = _m(f"✓ {processed} görsel işlendi → {out_dir}", f"✓ {processed} image(s) processed → {out_dir}")
        return {'FINISHED'}


class HASAR_UL_ImageList(UIList):
    bl_idname = "HASAR_UL_image_list"
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname):
        row = layout.row(align=True)
        row.prop(item, "selected", text="")
        row.label(text=item.name, icon='IMAGE_DATA')
        op = row.operator("hasar.remove_image", text="", icon='X')
        op.index = list(data.image_list).index(item)

class HASAR_UL_sinif_esik_list(UIList):
    bl_idname = "HASAR_UL_sinif_esik_list"
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.label(text=item.sinif_adi)
        row.prop(item, "esik", text="", slider=True)

class HASAR_PT_main_panel(Panel):
    bl_label = ""
    bl_idname = "HASAR_PT_main_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Damage Detect"
    bl_order = 2

    @classmethod
    def poll(cls, context):
        return context.scene.dd_active_module == 'YOLO'

    def draw_header(self, context):
        self.layout.label(text=t('mod_yolo', context))

    def draw(self, context):
        layout = self.layout
        props = context.scene.hasar_props

        box = layout.box()
        box.label(text=t('yolo_model', context), icon='TOOL_SETTINGS')
        row = box.row(align=True)
        row.prop(props, "model_path", text="")
        row.operator("hasar.browse_model", text="", icon='FILEBROWSER')
        box.operator("hasar.load_model", text=t('yolo_load_model', context), icon='PLAY')

        box = layout.box()
        box.label(text=t('yolo_images', context), icon='IMAGE_DATA')
        row = box.row(align=True)
        row.operator("hasar.add_images", text=t('yolo_add_imgs', context), icon='ADD')
        row.operator("hasar.clear_images", text=t('yolo_clear_imgs', context), icon='TRASH')
        if props.image_list:
            box.template_list("HASAR_UL_image_list", "", props, "image_list", props, "image_list_index", rows=4)

        box = layout.box()
        box.label(text=t('yolo_mode', context), icon='MOD_MULTIRES')
        box.prop(props, "use_tiled_inference", text=t('yolo_tiled', context), icon='ALIGN_JUSTIFY')
        if props.use_tiled_inference:
            sub = box.column(align=True)
            sub.prop(props, "tile_size", text=t('p_tile_size', context))
            sub.prop(props, "tile_overlap", text=t('p_tile_overlap', context), slider=True)
            sub.prop(props, "max_det", text=t('p_max_det', context))
            box.label(text=t('yolo_tiled_info', context), icon='INFO')

        if props.model_loaded and len(props.sinif_esikleri) > 0:
            box = layout.box()
            box.label(text=t('yolo_thresholds', context), icon='FILTER')
            box.label(text=t('yolo_thresholds_info1', context), icon='INFO')
            box.label(text=t('yolo_thresholds_info2', context))
            box.template_list(
                "HASAR_UL_sinif_esik_list", "",
                props, "sinif_esikleri",
                props, "sinif_esik_index",
                rows=min(len(props.sinif_esikleri), 6),
            )

        box = layout.box()
        box.label(text=t('yolo_output', context), icon='FILE_FOLDER')
        row = box.row(align=True)
        row.prop(props, "output_dir", text="")
        row.operator("hasar.browse_output", text="", icon='FILEBROWSER')

        box = layout.box()
        box.prop(props, "conf_threshold", text=t('yolo_conf', context), slider=True)

        layout.separator()
        row = layout.row()
        row.scale_y = 2.0
        row.enabled = (props.model_loaded and len(props.image_list) > 0 and bool(props.output_dir))
        row.operator("hasar.run_detection", text=t('yolo_start', context), icon='RENDER_STILL')

        if props.last_result:
            layout.box().label(text=props.last_result, icon='INFO')


# =====================================================================
#  SECTION 3 / 3  —  DAMAGE REPORT
# =====================================================================

PIL_AVAILABLE = False
NUMPY_AVAILABLE = False
SHAPELY_AVAILABLE = False

try:
    from PIL import Image, ImageDraw, ImageFont
    import base64
    import io
    PIL_AVAILABLE = True
    print("✅ PIL/Pillow loaded successfully!")
except ImportError as e:
    print(f"❌ PIL/Pillow could not be loaded: {e}")

try:
    import numpy as np
    NUMPY_AVAILABLE = True
    print("✅ NumPy loaded successfully!")
except ImportError as e:
    print(f"❌ NumPy could not be loaded: {str(e)}")

try:
    from shapely.geometry import Polygon, MultiPolygon, GeometryCollection
    from shapely.ops import unary_union
    SHAPELY_AVAILABLE = True
    print("✅ Shapely loaded successfully!")
except ImportError as e:
    print(f"❌ Shapely could not be loaded: {str(e)}")

DEFAULT_HASAR_RENKLERI = {
    "bitki": (0.0, 0.39, 0.0),
    "catlak": (0.78, 0.0, 0.0),
    "ciceklenme": (0.78, 0.78, 0.0),
    "leke": (0.0, 0.0, 0.78),
    "leke_beyaz": (0.39, 0.39, 1.0),
    "malzemekaybi": (1.0, 0.2, 0.0),
    "yosun": (0.0, 0.59, 0.0)
}

DEFAULT_PALET = dict(DEFAULT_HASAR_RENKLERI)
DEFAULT_PALET['diger'] = (0.5, 0.5, 0.5)
EXTRA_PALET_RENKLERI = [
    (0.55, 0.27, 0.07), (0.5, 0.0, 0.5), (0.0, 0.5, 0.5),
    (1.0, 0.5, 0.0), (0.9, 0.2, 0.6), (0.3, 0.3, 0.3),
]
_TIP_GUARD = False


def _norm_tip(tip):
    return str(tip).lower().replace("-", "_").replace(" ", "_")


def _palet_update(self, context):
    try:
        trigger_preview_update(self, context)
    except Exception:
        pass


class HasarRenkItem(PropertyGroup):
    tip: StringProperty(name="Key")
    ad: StringProperty(name="Display Name", default="", update=_palet_update)
    renk: FloatVectorProperty(name="Color", subtype='COLOR', size=3,
                              default=(0.5, 0.5, 0.5), min=0.0, max=1.0, update=_palet_update)
    ozel: BoolProperty(default=False)


class HasarRenkleri(PropertyGroup):
    # Eski sürüm alanları (geri uyumluluk / başlangıç değeri): palet listesi yoksa buradan okunur
    bitki: FloatVectorProperty(name="Vegetation Color", subtype='COLOR', default=(0.0, 0.39, 0.0), min=0.0, max=1.0)
    catlak: FloatVectorProperty(name="Crack Color", subtype='COLOR', default=(0.78, 0.0, 0.0), min=0.0, max=1.0)
    ciceklenme: FloatVectorProperty(name="Efflorescence Color", subtype='COLOR', default=(0.78, 0.78, 0.0), min=0.0, max=1.0)
    leke: FloatVectorProperty(name="Stain Color", subtype='COLOR', default=(0.0, 0.0, 0.78), min=0.0, max=1.0)
    leke_beyaz: FloatVectorProperty(name="White Stain Color", subtype='COLOR', default=(0.39, 0.39, 1.0), min=0.0, max=1.0)
    malzemekaybi: FloatVectorProperty(name="Material Loss Color", subtype='COLOR', default=(1.0, 0.2, 0.0), min=0.0, max=1.0)
    yosun: FloatVectorProperty(name="Moss Color", subtype='COLOR', default=(0.0, 0.59, 0.0), min=0.0, max=1.0)
    # Düzenlenebilir palet
    liste: CollectionProperty(type=HasarRenkItem)
    liste_index: IntProperty(default=0)


def _palet_item(renk_props, tip):
    n = _norm_tip(tip)
    for it in renk_props.liste:
        if it.tip == n:
            return it
    return None


def _palet_tip_ekle(scene, tip, ozel=True):
    """Palette yoksa tek bir türü ekler (rengi sırayla döngüden seçer)."""
    try:
        rp = scene.hasar_renkleri
    except Exception:
        return None
    n = _norm_tip(tip)
    if not n:
        return None
    it = _palet_item(rp, n)
    if it is not None:
        return it
    if n in DEFAULT_PALET:
        renk = tuple(getattr(rp, n, DEFAULT_PALET[n])) if hasattr(rp, n) else DEFAULT_PALET[n]
        ozel = False
    else:
        kullanilan = sum(1 for x in rp.liste if x.ozel)
        renk = EXTRA_PALET_RENKLERI[kullanilan % len(EXTRA_PALET_RENKLERI)]
    it = rp.liste.add()
    it.tip = n
    it.renk = renk
    it.ozel = bool(ozel)
    return it


def palet_esitle(scene):
    """Varsayılan türleri + hasar listelerindeki tüm türleri palete ekler. Eklenen sayısını döner."""
    try:
        rp = scene.hasar_renkleri
    except Exception:
        return 0
    onceki = len(rp.liste)
    for k in DEFAULT_PALET:
        _palet_tip_ekle(scene, k, ozel=False)
    try:
        for c in scene.hasar_raporu_props.cepheler:
            for h in c.hasarlar:
                if h.tip:
                    _palet_tip_ekle(scene, h.tip, ozel=True)
    except Exception:
        pass
    return len(rp.liste) - onceki


def _palet_baslangic():
    """Eklenti yüklenince / dosya açılınca paleti hazırlar."""
    try:
        for sc in bpy.data.scenes:
            palet_esitle(sc)
    except Exception:
        pass
    return None


def get_hasar_rengi(tip, context):
    renk_props = context.scene.hasar_renkleri
    tip_normalized = _norm_tip(tip)
    it = _palet_item(renk_props, tip_normalized)
    if it is not None:
        c = it.renk
        return (int(c[0] * 255), int(c[1] * 255), int(c[2] * 255))
    if tip_normalized in DEFAULT_HASAR_RENKLERI:
        c = getattr(renk_props, tip_normalized)
        return (int(c[0] * 255), int(c[1] * 255), int(c[2] * 255))
    return (128, 128, 128)


def _tip_listesi(context):
    """Seçilebilir hasar türleri: önce sabit sıra (indeksler dosyalarda saklı), sonra özel türler."""
    sirali = ['bitki', 'catlak', 'ciceklenme', 'leke', 'leke_beyaz', 'malzemekaybi', 'yosun', 'diger']
    try:
        for it in context.scene.hasar_renkleri.liste:
            if it.tip not in sirali:
                sirali.append(it.tip)
    except Exception:
        pass
    return sirali


_TIP_ITEMS_CACHE = []


def _tip_enum_items(self, context):
    ctx = context if context is not None else bpy.context
    items = []
    for n, k in enumerate(_tip_listesi(ctx)):
        items.append((k, hasar_display(k, ctx), "", 'NONE', n))
    _TIP_ITEMS_CACHE[:] = items
    return _TIP_ITEMS_CACHE


def _set_tip_enum(h):
    """tip_enum'u (düzenlendi bayrağını değiştirmeden) tip'e eşitler."""
    global _TIP_GUARD
    _TIP_GUARD = True
    try:
        try:
            h.tip_enum = _norm_tip(h.tip)
        except Exception:
            try:
                h.tip_enum = 'diger'
            except Exception:
                pass
    finally:
        _TIP_GUARD = False


def get_z_order(hasar):
    tip = hasar.tip.lower().replace("-", "_").replace(" ", "_")
    order = {
        "leke": 0,
        "leke_beyaz": 0,
        "ciceklenme": 1,
        "yosun": 2,
        "malzemekaybi": 3,
        "catlak": 4,
        "bitki": 5
    }
    return order.get(tip, 99)

def format_yuzde(deger):
    if deger == 0:
        return "0"
    formatted = f"{deger:.3f}"
    if '.' in formatted:
        formatted = formatted.rstrip('0').rstrip('.')
    return formatted

def is_point_in_polygon(x, y, poly):
    n = len(poly)
    inside = False
    p1x, p1y = poly[0]
    for i in range(n + 1):
        p2x, p2y = poly[i % n]
        if y > min(p1y, p2y):
            if y <= max(p1y, p2y):
                if x <= max(p1x, p2x):
                    if p1y != p2y:
                        xints = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                    if p1x == p2x or x <= xints:
                        inside = not inside
        p1x, p1y = p2x, p2y
    return inside


def parse_sinir_noktalari(s):
    if not s or not s.strip(): return None
    try:
        pts = json.loads(s)
        r = []
        for p in pts:
            if isinstance(p, dict): r.append((float(p.get('x',0)), float(p.get('y',0))))
            elif isinstance(p,(list,tuple)) and len(p)>=2: r.append((float(p[0]),float(p[1])))
        return r if len(r)>=3 else None
    except: return None

def poly_signed_area(pts):
    n = len(pts)
    a = 0.0
    for i in range(n):
        j = (i + 1) % n
        a += pts[i][0] * pts[j][1]
        a -= pts[j][0] * pts[i][1]
    return a / 2.0

def ensure_ccw(pts):
    if poly_signed_area(pts) < 0:
        return list(reversed(pts))
    return list(pts)

def sutherland_hodgman_clip(subject, clip):
    def inside(p, a, b):
        return (b[0]-a[0])*(p[1]-a[1]) - (b[1]-a[1])*(p[0]-a[0]) >= 0

    def inter(a, b, c, d):
        A1,B1 = b[1]-a[1], a[0]-b[0]; C1 = A1*a[0]+B1*a[1]
        A2,B2 = d[1]-c[1], c[0]-d[0]; C2 = A2*c[0]+B2*c[1]
        det = A1*B2 - A2*B1
        if abs(det) < 1e-10: return a
        return ((C1*B2-C2*B1)/det, (A1*C2-A2*C1)/det)

    subject_ccw = ensure_ccw(list(subject))
    clip_ccw = ensure_ccw(list(clip))

    out = subject_ccw
    n = len(clip_ccw)
    for i in range(n):
        if not out: return []
        inp = out[:]; out = []
        a = clip_ccw[i]; b = clip_ccw[(i+1) % n]
        for j in range(len(inp)):
            cur = inp[j]; prv = inp[j-1]
            if inside(cur, a, b):
                if not inside(prv, a, b): out.append(inter(prv, cur, a, b))
                out.append(cur)
            elif inside(prv, a, b):
                out.append(inter(prv, cur, a, b))
    return out

def hasar_poly_pts(hasar):
    if hasar.sekil_tipi == 'polygon' and hasar.poligon_noktalari:
        try:
            pts = json.loads(hasar.poligon_noktalari)
            r = [(float(p.get('x',0)), float(p.get('y',0))) if isinstance(p,dict)
                 else (float(p[0]), float(p[1])) for p in pts]
            if len(r) >= 3: return r
        except: pass
    x,y,w,h = hasar.x, hasar.y, hasar.genislik, hasar.yukseklik
    return [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]

def get_coords_from_polygon(geom):
    coords = []
    if geom.is_empty: return coords
    if isinstance(geom, Polygon):
        coords = list(geom.exterior.coords)
    elif isinstance(geom, (MultiPolygon, GeometryCollection)):
        polys = [g for g in getattr(geom, 'geoms', [geom]) if isinstance(g, Polygon)]
        if polys:
            largest_poly = max(polys, key=lambda p: p.area)
            coords = list(largest_poly.exterior.coords)
    return coords

def hasar_poligonu_kirp(hasar, sinir):
    subject = hasar_poly_pts(hasar)

    all_inside = all(is_point_in_polygon(p[0], p[1], sinir) for p in subject)
    if all_inside:
        return subject

    if SHAPELY_AVAILABLE:
        try:
            poly_sinir = Polygon(sinir)
            if not poly_sinir.is_valid: poly_sinir = poly_sinir.buffer(0)

            poly_subject = Polygon(subject)
            if not poly_subject.is_valid: poly_subject = poly_subject.buffer(0)

            clipped = poly_subject.intersection(poly_sinir)

            if clipped.is_empty:
                return None

            clipped_pts = get_coords_from_polygon(clipped)
            if len(clipped_pts) >= 3:
                return clipped_pts
            return None
        except Exception as e:
            print(f"Shapely clip error: {e}")
            return None
    else:
        clipped = sutherland_hodgman_clip(subject, sinir)
        return clipped if len(clipped) >= 3 else None


def polygon_alan_hesapla(points):
    n = len(points)
    if n < 3: return 0.0
    alan = 0.0
    for i in range(n):
        j = (i + 1) % n
        alan += points[i][0] * points[j][1]
        alan -= points[j][0] * points[i][1]
    return abs(alan) / 2.0

def goruntu_gecerli_alan_hesapla(img_path):
    if not img_path or not os.path.exists(img_path): return 0
    try:
        if PIL_AVAILABLE and NUMPY_AVAILABLE:
            img = Image.open(img_path)
            if img.mode in ('RGBA', 'LA'):
                alpha = np.array(img.split()[-1])
                return np.sum(alpha > 10)
            else:
                return img.size[0] * img.size[1]
        return 0
    except Exception: return 0

def hasar_alan_hesapla(hasar):
    if hasar.sekil_tipi == 'polygon' and hasar.poligon_noktalari:
        try:
            pts = json.loads(hasar.poligon_noktalari)
            coords = []
            for p in pts:
                if isinstance(p, dict): coords.append((p.get('x', 0), p.get('y', 0)))
                elif isinstance(p, (list, tuple)) and len(p) >= 2: coords.append((p[0], p[1]))
            if len(coords) >= 3: return polygon_alan_hesapla(coords)
        except Exception: pass
    return float(hasar.genislik * hasar.yukseklik)

def sinif_hasar_ozet_hesapla(cephe, img_path):
    sinir_pts = parse_sinir_noktalari(cephe.bina_siniri_noktalari)
    if sinir_pts:
        toplam_alan = polygon_alan_hesapla(sinir_pts)
    else:
        toplam_alan = goruntu_gecerli_alan_hesapla(img_path)
    if toplam_alan == 0: return {},{},{},{}

    try:
        img = Image.open(img_path)
        W, H = img.width, img.height
        valid_mask = np.ones((H, W), dtype=bool)
        if sinir_pts:
            sm = Image.new('L', (W, H), 0)
            ImageDraw.Draw(sm).polygon([(int(p[0]),int(p[1])) for p in sinir_pts], fill=255)
            valid_mask = np.array(sm) > 0
        elif img.mode in ('RGBA','LA'):
            valid_mask = np.array(img.split()[-1]) > 10

        def get_area(subset):
            mask = Image.new('L', (W, H), 0)
            d = ImageDraw.Draw(mask)
            for h in subset:
                if sinir_pts:
                    clipped = hasar_poligonu_kirp(h, sinir_pts)
                    if clipped and len(clipped)>=3:
                        d.polygon([(int(p[0]),int(p[1])) for p in clipped], fill=255)
                elif h.sekil_tipi=='polygon' and h.poligon_noktalari:
                    try:
                        pts=json.loads(h.poligon_noktalari)
                        coords=[(p.get('x',0),p.get('y',0)) if isinstance(p,dict) else (p[0],p[1]) for p in pts]
                        if len(coords)>=3: d.polygon(coords, fill=255)
                    except: pass
                else:
                    d.rectangle([h.x,h.y,h.x+h.genislik,h.y+h.yukseklik], fill=255)
            return float(np.sum((np.array(mask)>0) & valid_mask))

        g,y_,dz,m = {},{},{},{}
        for tip in set(h.tip for h in cephe.hasarlar):
            ht=[h for h in cephe.hasarlar if h.tip==tip]

            ay=get_area([h for h in ht if not h.manuel_eklendi and not h.duzenlendi])
            ad=get_area([h for h in ht if not h.manuel_eklendi and h.duzenlendi])
            am=get_area([h for h in ht if h.manuel_eklendi])

            a = ay + ad + am

            if a>0: g[tip]=(a/toplam_alan)*100
            if ay>0: y_[tip]=(ay/toplam_alan)*100
            if ad>0: dz[tip]=(ad/toplam_alan)*100
            if am>0: m[tip]=(am/toplam_alan)*100
        return g,y_,dz,m
    except Exception as e:
        print(f"Area calculation error: {e}"); return {},{},{},{}


def draw_polygon_if_exists(draw_obj, hasar, color, width, fill_color=None):
    if hasar.sekil_tipi == 'polygon' and hasar.poligon_noktalari and hasar.poligon_noktalari.strip():
        try:
            points = json.loads(hasar.poligon_noktalari)
            if isinstance(points, list) and len(points) >= 3:
                polygon_points = []
                for point in points:
                    if isinstance(point, dict):
                        polygon_points.append((int(point.get('x', hasar.x)), int(point.get('y', hasar.y))))
                    elif isinstance(point, (list, tuple)) and len(point) >= 2:
                        polygon_points.append((int(point[0]), int(point[1])))
                if len(polygon_points) >= 3:
                    if fill_color: draw_obj.polygon(polygon_points, fill=fill_color)
                    if width > 0: draw_obj.polygon(polygon_points, outline=color, width=width)
                    return True
        except Exception: pass
    if fill_color: draw_obj.rectangle([hasar.x, hasar.y, hasar.x + hasar.genislik, hasar.y + hasar.yukseklik], fill=fill_color)
    if width > 0: draw_obj.rectangle([hasar.x, hasar.y, hasar.x + hasar.genislik, hasar.y + hasar.yukseklik], outline=color, width=width)
    return False

# ──────────────────────────────────────────────
#  STİLİZE MİMARİ ÇİZGİ (rölöve tarzı) — taş derzleri ve kenarları
#  NOT: Eskiden cv2.imread(yol) kullanılıyordu; Windows'ta yolda Türkçe
#  karakter (ğ, ü, ş, ı...) olunca imread None döner ve sessizce orijinal
#  görsel çıkıyordu. Artık görsel PIL ile (unicode güvenli) okunup bellekte işleniyor.
# ──────────────────────────────────────────────
_STYLIZED_CACHE = {}


def render_stylized_architectural(pil_img, detay=1.0, cache_key=None, kalinlik=1.0, gurultu=0.5):
    """Foto-gerçekçi cephe görselinden TEKNİK MİMARİ ÇİZİM (rölöve tarzı) üretir:
    beyaz kağıt, siyah çizgiler; taş sıra çizgileri (yatay derzler), dikey derzler,
    ikincil kenarlar (kemer/eğri) ve bina silüeti ayrı çizgi ağırlıklarıyla çizilir.
    Dönüş: RGBA PIL görseli (zemin şeffaflığı korunur)."""
    key = (cache_key, round(float(detay), 2), round(float(kalinlik), 2), round(float(gurultu), 2), pil_img.size) if cache_key else None
    if key and key in _STYLIZED_CACHE:
        return _STYLIZED_CACHE[key].copy()

    try:
        out = _stylize_cv2(pil_img, detay, kalinlik, gurultu)
    except Exception as e:
        print(f"[Stilize] OpenCV yolu başarısız ({e!r}) — PIL yedek yöntemi kullanılıyor")
        out = _stylize_pil_fallback(pil_img, detay)

    if key:
        if len(_STYLIZED_CACHE) >= 3:
            _STYLIZED_CACHE.pop(next(iter(_STYLIZED_CACHE)))
        _STYLIZED_CACHE[key] = out
    return out.copy()


def _stylize_line_response(g32, vertical, s, spacings):
    """Belirli yöndeki KOYU ince çizgileri (derzleri) bulan dedektör: çizgi boyunca uzun, enine dar
    anizotropik Gauss + 'her iki yandan da daha koyu' koşulu. min() sayesinde tek taraflı basamak
    kenarları (taş tonu farkı) elenir; yalnızca gerçek ince koyu çizgiler kalır."""
    import cv2
    if vertical:
        gb = cv2.GaussianBlur(g32, (0, 0), sigmaX=1.2 * s, sigmaY=7.0 * s)
    else:
        gb = cv2.GaussianBlur(g32, (0, 0), sigmaX=7.0 * s, sigmaY=1.2 * s)
    best = None
    for d in spacings:
        kl = np.zeros((1, 2 * d + 1), np.float32) if vertical else np.zeros((2 * d + 1, 1), np.float32)
        kr = kl.copy()
        if vertical:
            kl[0, 0] = 1; kl[0, d] = -1; kr[0, 2 * d] = 1; kr[0, d] = -1
        else:
            kl[0, 0] = 1; kl[d, 0] = -1; kr[2 * d, 0] = 1; kr[d, 0] = -1
        r = np.minimum(cv2.filter2D(gb, cv2.CV_32F, kl), cv2.filter2D(gb, cv2.CV_32F, kr))
        best = r if best is None else np.maximum(best, r)
    return np.maximum(best, 0)


def _stylize_ridge(resp, vertical, half):
    """Çizgiye DİK yönde yerel maksimum: kalın tepkiyi 1-2 px'lik ince sırta indirir."""
    import cv2
    el = np.ones((1, 2 * half + 1), np.uint8) if vertical else np.ones((2 * half + 1, 1), np.uint8)
    return resp >= cv2.dilate(resp, el) - 1e-6


def _stylize_hysteresis(resp, ridge, valid, hi_pct, lo_ratio):
    import cv2
    hi = float(np.percentile(resp[valid], hi_pct))
    lo = hi * lo_ratio
    strong = ridge & (resp > hi) & valid
    weak = (ridge & (resp > lo) & valid).astype(np.uint8)
    n, lab = cv2.connectedComponents(cv2.dilate(weak, np.ones((3, 3), np.uint8)), connectivity=8)
    keep = np.zeros(n, bool)
    keep[np.unique(lab[strong])] = True
    keep[0] = False
    return keep[lab] & ridge & (resp > lo)


def _stylize_vertical_by_runs(g32, H, valid, s, pct, detay):
    """Dikey derzleri, yatay derzlerle (sıra çizgileri) sınırlanan her SIRA içinde, sıra yüksekliği
    boyunca ENTEGRE edilmiş çizgi tepkisinden çıkarır. Entegrasyon (≈ bir taş yüksekliği) gürültüyü
    çok bastırır; çıkan derzler tam sıra yüksekliğinde, yatay derze oturan temiz çizgilerdir."""
    import cv2
    h, w = g32.shape
    local = cv2.GaussianBlur(g32, (0, 0), 14 * s)
    spac = sorted({max(1, int(round(x * s))) for x in (1.0, 2.0, 3.0)})
    gb = cv2.GaussianBlur(g32, (0, 0), sigmaX=1.0 * s, sigmaY=1.5 * s)
    best = None
    for d in spac:
        kl = np.zeros((1, 2 * d + 1), np.float32); kr = kl.copy()
        kl[0, 0] = 1; kl[0, d] = -1; kr[0, 2 * d] = 1; kr[0, d] = -1
        r = np.minimum(cv2.filter2D(gb, cv2.CV_32F, kl), cv2.filter2D(gb, cv2.CV_32F, kr))
        best = r if best is None else np.maximum(best, r)
    resp = np.maximum(best, 0) / (local + 25.0)

    # Sıra bölgeleri: yatay derz çizgilerinin dışında kalan alan, dikeyde parça (run) parça
    Hc = cv2.morphologyEx(H.astype(np.uint8), cv2.MORPH_CLOSE,
                          cv2.getStructuringElement(cv2.MORPH_RECT, (max(3, int(30 * s)) | 1, 1)))
    Hc = cv2.dilate(Hc, cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(3, int(4 * s)) | 1)))
    ok = valid & (Hc == 0)
    M = ok.astype(np.uint8)
    if not M.any():
        return np.zeros((h, w), bool)
    start = (M == 1) & (np.vstack([np.zeros((1, w), np.uint8), M[:-1]]) == 0)
    rid = np.cumsum(start, axis=0).astype(np.int64) * M
    chunk = max(30, int(110 * s))              # H çizgisi bulunamayan yerlerde parça boyu sınırı
    nchunk = h // chunk + 2
    yy = (np.arange(h)[:, None] // chunk).astype(np.int64)
    K = (int(rid.max()) + 1) * nchunk + 2
    gid = (rid * nchunk + yy) + np.arange(w, dtype=np.int64)[None, :] * K
    flat = gid[M == 1]
    uniq, inv = np.unique(flat, return_inverse=True)
    sums = np.bincount(inv, weights=resp[M == 1])
    cnts = np.bincount(inv)
    mean = sums / np.maximum(cnts, 1)
    mean[cnts < max(10, int(18 * s))] = 0                 # çok kısa kırıntı parçalar
    P = np.zeros((h, w), np.float32)
    P[M == 1] = mean[inv].astype(np.float32)

    # x yönünde yerel maksimum (ince çizgi) + eşik + yerel zemine göre belirginlik
    half = max(2, int(12 * s))          # iki dikey derz bu kadar yakın olamaz → en güçlüsünü tut
    ridge = (P >= cv2.dilate(P, np.ones((1, 2 * half + 1), np.uint8)) - 1e-9) & (P > 0)
    thr = float(np.percentile(P[ok], np.clip(pct - 3.0 * (detay - 1.0) * 2.0, 85.0, 99.8)))
    bgP = cv2.blur(P, (max(9, int(70 * s)) | 1, 1))
    return ridge & (P > thr) & (P > 2.5 * bgP)


def _stylize_detect(rgb, valid, detay, s, nf=1.0):
    """Çalışma çözünürlüğünde çizgi maskelerini üretir: (H, V, minor)."""
    import cv2
    h, w = valid.shape
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    gray[~valid] = int(np.median(gray[valid]))
    g32 = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray).astype(np.float32)

    # 1) Yatay derzler (sıra çizgileri): uzun ve neredeyse yatay bileşenler
    local = cv2.GaussianBlur(g32, (0, 0), 14 * s)
    spac = sorted({max(1, int(round(x * s))) for x in (1.0, 2.0, 3.0)})
    rH = _stylize_line_response(g32, False, s, spac) / (local + 25.0)
    hi_pct = float(np.clip(96.0 - 4.0 * (detay - 1.0) * 2.0, 85.0, 99.0))
    ridgeH = _stylize_ridge(rH, False, max(2, int(10 * s)))
    mH = _stylize_hysteresis(rH, ridgeH, valid, hi_pct, 0.5).astype(np.uint8)
    mH = cv2.morphologyEx(mH, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (max(3, int(30 * s)) | 1, 1)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(mH, connectivity=8)
    Lmin = max(20, int(80 * s * nf / detay ** 0.5))  # sıra çizgileri uzundur; kısa yatay parçalar doku gürültüsüdür
    keep = (st[:, cv2.CC_STAT_WIDTH] >= Lmin) & (st[:, cv2.CC_STAT_WIDTH] >= 5.0 * st[:, cv2.CC_STAT_HEIGHT])
    keep[0] = False
    H = keep[lab]

    # 2) Dikey derzler: sıra içi entegrasyon
    V = _stylize_vertical_by_runs(g32, H, valid, s, 96.5 + 2.0 * (nf - 1.0), detay)

    # 3) İkincil kenarlar (kemer/eğri/eğik): yalnızca uzun ince Canny bileşenleri
    gs = cv2.GaussianBlur(g32.astype(np.uint8), (0, 0), 1.5 * s)
    mag = np.abs(cv2.Sobel(gs, cv2.CV_32F, 1, 0, ksize=3)) + np.abs(cv2.Sobel(gs, cv2.CV_32F, 0, 1, ksize=3))
    hi = max(8.0, float(np.percentile(mag[valid], np.clip(95.0 - 3.0 * (detay - 1.0) * 2.0, 82.0, 98.5))))
    canny = (cv2.Canny(gs, hi * 0.45, hi) > 0) & valid
    canny8 = cv2.morphologyEx(canny.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(canny8, connectivity=8)
    maxdim = np.maximum(st[:, cv2.CC_STAT_WIDTH], st[:, cv2.CC_STAT_HEIGHT])
    area = st[:, cv2.CC_STAT_AREA]
    keep = (maxdim >= 45 * s * nf / detay ** 0.5) & (area <= maxdim * (4.5 * s + 2.0))
    keep[0] = False
    minor = keep[lab]
    near = cv2.dilate((H | V).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(9 * s) | 1,) * 2)) > 0
    return H, V, minor & ~near


def _stylize_cv2(pil_img, detay, kalinlik=1.0, gurultu=0.5):
    import cv2
    rgba = np.array(pil_img.convert('RGBA'))
    h, w = rgba.shape[:2]
    rgb, alpha = rgba[..., :3], rgba[..., 3]

    valid = alpha > 20
    if valid.all():
        # Alfa kanalı yoksa: saf siyah zemin = geçersiz sayılır (ortofoto arka planı)
        black = rgb.max(axis=2) <= 4
        if black.mean() > 0.02:
            valid = ~cv2.morphologyEx(black.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)).astype(bool)
    # Saf beyaz geniş zemin (görsel kenarına bağlı) çizim dışı tutulur; çıktıda da beyaz kalır
    white = (rgb.min(axis=2) >= 247) & valid
    n_w, lab_w, st_w, _ = cv2.connectedComponentsWithStats(white.astype(np.uint8), connectivity=4)
    bg = np.zeros((h, w), dtype=bool)
    for i in range(1, n_w):
        x0, y0, ww, hh, ar = st_w[i]
        if ar >= 0.002 * h * w and (x0 == 0 or y0 == 0 or x0 + ww >= w or y0 + hh >= h):
            bg |= (lab_w == i)
    paper_ok = valid.copy()             # çıktıda opak/saydam kalacak alan
    valid = valid & ~bg                 # çizgi hesabı yapılacak gerçek içerik
    if valid.sum() < 100:
        raise ValueError("geçerli piksel yok")

    detay = float(np.clip(detay, 0.4, 2.5))
    kalinlik = float(np.clip(kalinlik, 0.4, 3.0))
    nf = 0.5 + float(np.clip(gurultu, 0.0, 1.0))      # gürültü filtresi: 0 → hassas (0.5×), 1 → sert (1.5×)
    s = max(max(h, w) / 2000.0, 0.5)

    # Çok büyük ortofotolarda algılama daha düşük çözünürlükte yapılır (bellek/süre), çizim tam çözünürlükte
    MAXD = 3600
    f = min(1.0, MAXD / float(max(h, w)))
    if f < 1.0:
        wh = (max(1, int(w * f)), max(1, int(h * f)))
        rgb_w = cv2.resize(rgb, wh, interpolation=cv2.INTER_AREA)
        valid_w = cv2.resize(valid.astype(np.uint8), wh, interpolation=cv2.INTER_NEAREST) > 0
        s_w = max(max(wh) / 2000.0, 0.5)
        H, V, minor = _stylize_detect(rgb_w, valid_w, detay, s_w, nf)
        up = lambda m: cv2.resize(m.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST) > 0
        H, V, minor = up(H), up(V), up(minor)
    else:
        H, V, minor = _stylize_detect(rgb, valid, detay, s, nf)

    edge = cv2.morphologyEx(valid.astype(np.uint8), cv2.MORPH_GRADIENT,
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))) > 0

    # Çizgi hiyerarşisi: silüet (en kalın) > taş derzleri > ikincil kenarlar (ince, gri)
    def stroke(mask, px):
        px = max(1, int(round(px)))
        m = mask.astype(np.uint8)
        if px > 1:
            m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (px, px)))
        return cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.5 * max(s, 1.0))

    ink_joint = np.clip(np.maximum(stroke(H, 1.7 * s * kalinlik), stroke(V, 1.7 * s * kalinlik)), 0, 1)
    ink_minor = np.clip(stroke(minor, 1.0 * s * kalinlik), 0, 1) * 0.65
    ink_edge = np.clip(stroke(edge, 2.4 * s * kalinlik), 0, 1)

    out = np.full((h, w, 3), 255.0, np.float32)
    for ink, col in ((ink_minor, (95, 95, 100)), (ink_joint, (22, 22, 26)), (ink_edge, (10, 10, 12))):
        out = out * (1 - ink[..., None]) + np.array(col, np.float32) * ink[..., None]
    out = np.clip(out, 0, 255).astype(np.uint8)

    a = alpha.copy() if (alpha < 255).any() else np.full((h, w), 255, np.uint8)
    a = np.where(paper_ok, a, 0).astype(np.uint8)
    return Image.fromarray(np.dstack([out, a]))


def _stylize_pil_fallback(pil_img, detay):
    """OpenCV yoksa: PIL ile basit ama yine de çizgisel (beyaz kağıt, koyu çizgi) bir sonuç."""
    from PIL import ImageFilter, ImageOps
    rgba = pil_img.convert('RGBA')
    alpha = rgba.getchannel('A')
    g = ImageOps.autocontrast(ImageOps.equalize(rgba.convert('L')), cutoff=1)
    g = g.filter(ImageFilter.GaussianBlur(1.2))
    arr = np.array(g.filter(ImageFilter.FIND_EDGES)).astype(np.float32)
    thr = np.percentile(arr, 92.0 - 4.0 * (float(detay) - 1.0))
    ink = (arr > thr).astype(np.float32)
    out = (255.0 * (1 - ink) + 30.0 * ink).astype(np.uint8)
    res = Image.fromarray(out).convert('RGBA')
    res.putalpha(alpha)
    return res


def build_annotated_image_base64(cephe, hasarlar, mod, context):
    if not PIL_AVAILABLE: return ""
    try:
        props = context.scene.hasar_raporu_props
        sorted_hasarlar = sorted(hasarlar, key=get_z_order)

        if mod == 'DEPTHMAP' and cephe.depth_map_path:
            base_image_path = cephe.depth_map_path
            is_depth_map = True
        elif mod in ['HEATMAP', 'STYLIZED'] and cephe.image_path_raw:
            base_image_path = cephe.image_path_raw
            is_depth_map = False
        else:
            base_image_path = cephe.image_path if cephe.image_path else cephe.image_path_raw
            is_depth_map = False

        if not base_image_path or not os.path.exists(base_image_path): return ""
        image = Image.open(base_image_path)

        if is_depth_map and image.mode == 'L':
            # Gri tonlu derinlik haritası → renkli harita. (Eski kod önce RGB'ye çevirip
            # 3 kanallı diziyi tekrar 3 kanala istifliyordu → şekil hatası, derinlik
            # modu sessizce boş dönüyordu.)
            img_array = np.array(image).astype(np.float32)
            img_min, img_max = img_array.min(), img_array.max()
            if img_max > img_min:
                normalized = (img_array - img_min) / (img_max - img_min)
                r, g, b = (normalized * 255).astype(np.uint8), ((1 - np.abs(normalized - 0.5) * 2) * 255).astype(np.uint8), ((1 - normalized) * 255).astype(np.uint8)
                colored = np.stack([r, g, b], axis=2)
                image = Image.fromarray(colored).convert('RGB')
            else:
                image = image.convert('RGB')

        # Tüm gösterim modları AYNI piksel boyutunda olsun. Derinlik haritası farklı
        # çözünürlükte olabilir; boyut farklıysa modlar arası geçişte Image Editor'de
        # görüntü "birden uzaklaşır/yakınlaşır" ve hasar koordinatları da kayar.
        ref_path = cephe.image_path_raw if cephe.image_path_raw else cephe.image_path
        if is_depth_map and ref_path and os.path.exists(ref_path):
            try:
                with Image.open(ref_path) as _ref:
                    ref_size = _ref.size
                if image.size != ref_size:
                    if image.mode not in ('RGB', 'RGBA'):
                        image = image.convert('RGB')
                    image = image.resize(ref_size, Image.BILINEAR)
            except Exception as _e:
                print(f"[Rapor] Normal haritası boyutlandırılamadı: {_e}")

        original_mode = image.mode
        has_alpha = (original_mode == 'RGBA' or original_mode == 'LA')

        if mod == 'STYLIZED':
            try:
                _mt = os.path.getmtime(base_image_path)
            except Exception:
                _mt = 0
            image = render_stylized_architectural(
                image.convert('RGBA'), props.stylized_detay,
                cache_key=(base_image_path, _mt), kalinlik=props.stylized_cizgi,
                gurultu=props.stylized_gurultu,
            )
        else:
            image = image.convert('RGBA')

        font_size = max(10, min(image.width, image.height) // 60)
        font = None
        for font_path in ["arial.ttf", "/System/Library/Fonts/Arial.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", "C:/Windows/Fonts/arial.ttf"]:
            try: font = ImageFont.truetype(font_path, font_size); break
            except: continue
        if font is None: font = ImageFont.load_default()

        overlay = Image.new('RGBA', image.size, (255, 255, 255, 0))
        draw_overlay = ImageDraw.Draw(overlay)

        if mod == 'HEATMAP':
            for hasar in sorted_hasarlar:
                color = get_hasar_rengi(hasar.tip, context)
                alpha = int(255 * props.heatmap_opacity)
                draw_polygon_if_exists(draw_overlay, hasar, color, 0, (*color, alpha))

            image = Image.alpha_composite(image, overlay)
            draw = ImageDraw.Draw(image)
            for hasar in sorted_hasarlar:
                color = get_hasar_rengi(hasar.tip, context)
                draw_polygon_if_exists(draw, hasar, color, 1)

                if props.show_heatmap_labels:
                    tip_display = hasar_display(hasar.tip, context)
                    label = f"{tip_display} {hasar.guven:.0f}"
                    bbox_text = draw.textbbox((0, 0), label, font=font)
                    tw, th = bbox_text[2] - bbox_text[0], bbox_text[3] - bbox_text[1]
                    ly = max(0, hasar.y - th - 2)
                    draw.rectangle([hasar.x, ly, hasar.x + tw + 2, ly + th + 2], fill=color)
                    draw.text((hasar.x + 1, ly + 1), label, fill=(255, 255, 255), font=font)

        elif mod == 'STYLIZED':
            # Hasarlar taş çizgilerinin üstüne yarı saydam dolgu + opak kontur olarak çizilir;
            # dolgu yoğunluğu ve kontur kalınlığı arayüzden ayarlanır (çizgiler altta görünmeye devam eder).
            kontur_px = max(1, int(round(min(image.width, image.height) / 1500 * props.stylized_hasar_kontur)))
            dolgu_a = int(255 * props.stylized_opacity)          # dolgu yoğunluğu doğrudan kaydırıcıdan
            for hasar in sorted_hasarlar:
                color = get_hasar_rengi(hasar.tip, context)
                draw_polygon_if_exists(draw_overlay, hasar, (*color, 255), kontur_px, (*color, dolgu_a))
            image = Image.alpha_composite(image, overlay)

        elif mod == 'DEPTHMAP':
            DEPTHMAP_SINIFLAR = {'catlak', 'malzemekaybi'}
            if props.show_depthmap_damages:
                for hasar in sorted_hasarlar:
                    tip_norm = hasar.tip.lower().replace('-', '_').replace(' ', '_')
                    if tip_norm not in DEPTHMAP_SINIFLAR: continue

                    dark_color = (60, 0, 10)
                    draw_polygon_if_exists(draw_overlay, hasar, dark_color, 1, (*dark_color, 180))
                image = Image.alpha_composite(image, overlay)

        buffered = io.BytesIO()
        if has_alpha or mod in ['HEATMAP', 'STYLIZED', 'DEPTHMAP']: image.save(buffered, format="PNG")
        else: image.convert('RGB').save(buffered, format="PNG")

        return f"data:image/png;base64,{base64.b64encode(buffered.getvalue()).decode()}"

    except Exception as e:
        print(f"Annotated image error ({mod}): {str(e)}")
        return ""

def get_selected_hasar(cephe):
    """Listede şu an seçili (secili=True) olan hasarı döndürür, yoksa None."""
    for h in cephe.hasarlar:
        if h.secili:
            return h
    return None


def _draw_active_highlight(image, hasar, context):
    """Odaklanılan hasarı (sarı çerçeve + 'AKTİF' etiketi) görselin üstüne çizer."""
    image = Image.alpha_composite(image.convert('RGBA'), Image.new('RGBA', image.size, (0, 0, 0, 40)))
    draw = ImageDraw.Draw(image)
    color = (255, 255, 0, 255)

    drawn = False
    if hasar.sekil_tipi == 'polygon' and hasar.poligon_noktalari:
        try:
            points = json.loads(hasar.poligon_noktalari)
            polygon_points = []
            for p in points:
                if isinstance(p, dict): polygon_points.append((int(p.get('x', 0)), int(p.get('y', 0))))
                elif isinstance(p, (list, tuple)): polygon_points.append((int(p[0]), int(p[1])))
            if len(polygon_points) >= 3:
                draw.polygon(polygon_points, outline=color, width=4)
                for px, py in polygon_points:
                    draw.ellipse([px-4, py-4, px+4, py+4], fill=(255, 0, 0, 255))
                drawn = True
        except Exception:
            pass
    if not drawn:
        draw.rectangle([hasar.x, hasar.y, hasar.x + hasar.genislik, hasar.y + hasar.yukseklik], outline=color, width=4)

    font_size = max(14, min(image.width, image.height) // 40)
    font = None
    for font_path in ["arial.ttf", "/System/Library/Fonts/Arial.ttf", "C:/Windows/Fonts/arial.ttf"]:
        try: font = ImageFont.truetype(font_path, font_size); break
        except Exception: continue
    if font is None: font = ImageFont.load_default()

    try: en = (context.scene.dd_dil == 'EN')
    except Exception: en = False
    label = f"{'ACTIVE' if en else 'AKTİF'}: {hasar_display(hasar.tip, context).upper()}"
    bbox_text = draw.textbbox((0, 0), label, font=font)
    tw, th = bbox_text[2] - bbox_text[0], bbox_text[3] - bbox_text[1]
    label_y = max(0, hasar.y - th - 6)
    draw.rectangle([hasar.x, label_y, hasar.x + tw + 6, label_y + th + 6], fill=(0, 0, 0, 255), outline=color, width=1)
    draw.text((hasar.x + 3, label_y + 3), label, fill=color, font=font)
    return image


def render_preview_pil(context, cephe, mod, highlight_hasar=None):
    """Seçilen gösterim modunun (HEATMAP/STYLIZED/DEPTHMAP/ORIGINAL) PIL RGBA görselini
    üretir; verilmişse odaklanılan hasarı da üstüne çizer."""
    if mod == 'ORIGINAL':
        path = cephe.image_path_raw if cephe.image_path_raw else cephe.image_path
        if not path or not os.path.exists(path):
            return None
        img = Image.open(path).convert('RGBA')
    else:
        data = build_annotated_image_base64(cephe, cephe.hasarlar, mod, context)
        if not data or not data.startswith("data:image"):
            return None
        img = Image.open(io.BytesIO(base64.b64decode(data.split(',')[1]))).convert('RGBA')
    if highlight_hasar is not None:
        img = _draw_active_highlight(img, highlight_hasar, context)
    return img


def _bi(context, tr, en):
    """Arayüz diline (dd_dil) göre mesaj seçer."""
    try:
        return en if context.scene.dd_dil == 'EN' else tr
    except Exception:
        return tr


def _image_editor_spaces(context):
    """Şu anki ekrandaki tüm Image Editor alanlarının (area, space) çiftleri."""
    out = []
    scr = getattr(context, "screen", None)
    if scr is None:
        return out
    for area in scr.areas:
        if area.type == 'IMAGE_EDITOR':
            for space in area.spaces:
                if space.type == 'IMAGE_EDITOR':
                    out.append((area, space))
    return out


def _preview_image_from_file(cephe, pil_img):
    """Önizlemeyi geçici bir PNG'ye yazıp Blender'a YÜKLER (ya da mevcut görseli yeniden okur).
    Piksel API'sine (Image.pixels) hiç dokunmadığı için Blender sürümlerinden bağımsız ve en güvenilir
    yöntemdir. Her cephe için TEK kalıcı veri bloğu kullanılır; mod değişince yalnızca `reload()` yapılır,
    böylece Image Editor'ün yakınlaştırma/kaydırma durumu bozulmaz."""
    import tempfile, hashlib, re
    name = f"preview_live_{cephe.name}"
    safe = re.sub(r'[^0-9A-Za-z_-]', '_', cephe.name)[:24] or 'cephe'
    tag = hashlib.md5(cephe.name.encode('utf-8')).hexdigest()[:6]
    folder = os.path.join(tempfile.gettempdir(), "dd_preview")
    os.makedirs(folder, exist_ok=True)
    tmp = os.path.join(folder, f"preview_{safe}_{tag}.png")
    pil_img.convert('RGBA').save(tmp, format='PNG', compress_level=1)

    img = bpy.data.images.get(name)
    if img is not None:
        same_file = False
        try:
            same_file = (img.source == 'FILE' and
                         os.path.normcase(os.path.abspath(bpy.path.abspath(img.filepath))) == os.path.normcase(os.path.abspath(tmp)))
        except Exception:
            pass
        if not same_file:                       # eski piksel tabanlı/üretilmiş veri bloğu → değiştir
            bpy.data.images.remove(img)
            img = None
    if img is None:
        img = bpy.data.images.load(tmp, check_existing=False)
        img.name = name
    else:
        img.reload()
    return img


def _preview_image_from_pixels(cephe, pil_img):
    """Yedek yöntem: boş görsel oluşturup pikselleri doğrudan yazar."""
    name = f"preview_live_{cephe.name}"
    w, h = pil_img.width, pil_img.height
    img = bpy.data.images.get(name)
    if img is None:
        img = bpy.data.images.new(name, w, h, alpha=True)
    elif tuple(img.size) != (w, h):
        img.scale(w, h)
    arr = np.asarray(pil_img.convert('RGBA'), dtype=np.float32) / 255.0
    arr = np.ascontiguousarray(arr[::-1])          # Blender pikselleri alttan üste dizilir
    img.pixels.foreach_set(arr.ravel())
    img.update()
    return img


def push_preview_to_editor(context, cephe, pil_img):
    """Önizlemeyi Image Editor'e yollar. Dosya tabanlı yöntem denenir; başarısız olursa piksel yöntemi
    yedek olarak kullanılır; ikisi de başarısız olursa istisna yükseltilir (sessiz kalmaz).
    Zaten bu görsel gösteriliyorsa editöre yeniden atama yapılmaz (görünüm korunur)."""
    import traceback
    props = context.scene.hasar_raporu_props
    try:
        blender_img = _preview_image_from_file(cephe, pil_img)
    except Exception as e1:
        print("[DD] Dosya tabanlı önizleme başarısız, piksel yöntemi deneniyor:", repr(e1))
        traceback.print_exc()
        blender_img = _preview_image_from_pixels(cephe, pil_img)

    props.preview_image_name = blender_img.name
    for area, space in _image_editor_spaces(context):
        if space.image != blender_img:
            space.image = blender_img          # zaten bu görsel gösteriliyorsa DOKUNMA
        area.tag_redraw()
    return blender_img


def trigger_preview_update(self, context):
    if not hasattr(context.scene, 'hasar_raporu_props'): return
    props = context.scene.hasar_raporu_props
    if not props.active_preview_mod: return
    if not PIL_AVAILABLE or not NUMPY_AVAILABLE: return
    try:
        if props.active_cephe_index >= len(props.cepheler): return
        cephe = props.cepheler[props.active_cephe_index]
        # Yalnızca şu an Image Editor'de gösterilen önizleme bu cepheye aitse güncelle
        if props.preview_image_name != f"preview_live_{cephe.name}": return
        if props.preview_image_name not in bpy.data.images: return
        pil = render_preview_pil(context, cephe, props.active_preview_mod, get_selected_hasar(cephe))
        if pil is not None:
            push_preview_to_editor(context, cephe, pil)
    except Exception as e:
        print("Live preview update error:", e)


def on_hasar_tip_degisti(self, context):
    if _TIP_GUARD:
        return
    self.duzenlendi = True

class HasarItem(PropertyGroup):
    tip: StringProperty(name="Type")
    tip_enum: EnumProperty(
        name="Damage Type",
        items=_tip_enum_items,
        update=on_hasar_tip_degisti,
    )
    alt_sinif: StringProperty(name="Subclass", default="")
    x: IntProperty(name="X")
    y: IntProperty(name="Y")
    genislik: IntProperty(name="Width")
    yukseklik: IntProperty(name="Height")
    guven: FloatProperty(name="Confidence", min=0.0, max=100.0)
    ozel_notlar: StringProperty(name="Notes", default="")
    secili: BoolProperty(name="Selected", default=False)
    manuel_eklendi: BoolProperty(name="Manually Added", default=False)
    duzenlendi: BoolProperty(name="Edited", default=False)
    genisletildi: BoolProperty(name="Expanded", default=False)
    sekil_tipi: EnumProperty(items=[('box', 'Box', ''), ('polygon', 'Polygon', '')], default='box')
    poligon_noktalari: StringProperty(name="Polygon Points", default="")


class CepheItem(PropertyGroup):
    name: StringProperty(name="Facade Name", default="New Facade")
    cephe_notu: StringProperty(name="Author Note", default="")
    image_path_raw: StringProperty(name="Raw Image", subtype='FILE_PATH', default="")
    image_path: StringProperty(name="Labeled Image", subtype='FILE_PATH', default="")
    hasar_json_path: StringProperty(name="YOLO JSON", subtype='FILE_PATH', default="")
    depth_map_path: StringProperty(name="Normal Map", subtype='FILE_PATH', default="")
    hasarlar: CollectionProperty(type=HasarItem)
    bina_siniri_noktalari: StringProperty(name="Building Boundary", default="")

def update_cephe_listesi(self, context):
    current_count = len(self.cepheler)
    target_count = self.cephe_sayisi
    if target_count > current_count:
        for i in range(current_count, target_count):
            cephe = self.cepheler.add()
            cephe.name = f"Cephe {i+1}"
    elif target_count < current_count:
        for i in range(current_count - 1, target_count - 1, -1):
            self.cepheler.remove(i)


# =====================================================================
#  MULTILINGUAL REPORT DICTIONARY (i18n) — HTML output
# =====================================================================
REPORT_I18N = {
    'TR': {
        'rapor_baslik':              'Hasar Tespit Raporu',
        'proje_adi':                 'Proje Adı',
        'proje_adresi':              'Proje Adresi',
        'rapor_tarihi':              'Rapor Tarihi',
        'hazirlayan':                'Hazırlayan',
        'incelenen_cephe':           'İncelenen Cephe Sayısı',
        'bina_detayli':              'Bina Detaylı Bilgileri',
        'yazar_notu':                'Yazar Notu',
        'cephe_geneli_ozet':         '📊 Cephe Geneli Hasar Yüzdesi Özeti (Kaynak Analizi)',
        'hasar_tipi':                'Hasar Tipi',
        'toplam_alan':               'Toplam Alan (%)',
        'yapay_zeka_yolo':           'Yapay Zeka (YOLO) (%)',
        'duzenlenmis_yolo':          'Düzenlenmiş YOLO (%)',
        'manuel_eklenen':            'Manuel Eklenen (%)',
        'adet_baslik':               '🔢 Hasar Bölgesi Adet Özeti',
        'toplam_adet':               'Toplam Adet',
        'yolo_kisa':                 'YOLO',
        'duzenlenmis_kisa':          'Düzenlenmiş',
        'manuel_kisa':               'Manuel',
        'bolge':                     'bölge',
        'hasar_yok':                 '✅ Bu cephede hasar tespit edilmemiştir.',
        'goruntu_yok':               '📷 Görüntü yüklenmemiş',
        'renk_anteti':               '🎨 Hasar Renk Anteti:',
        'yogunluk':                  'Yoğunluk Haritası',
        'stilize':                   'Stilize Mimari Çizgisel',
        'derinlik':                  'Normal Haritası (Yapısal Hasarlar)',
        'tespit_edildi':             'hasar bölgesinde tespit edilmiştir',
    },
    'EN': {
        'rapor_baslik':              'Damage Assessment Report',
        'proje_adi':                 'Project Name',
        'proje_adresi':              'Project Address',
        'rapor_tarihi':              'Report Date',
        'hazirlayan':                'Prepared By',
        'incelenen_cephe':           'Number of Facades Analyzed',
        'bina_detayli':              'Building Details',
        'yazar_notu':                'Author Note',
        'cephe_geneli_ozet':         '📊 Facade-Wide Damage Percentage Summary (Source Analysis)',
        'hasar_tipi':                'Damage Type',
        'toplam_alan':               'Total Area (%)',
        'yapay_zeka_yolo':           'AI (YOLO) (%)',
        'duzenlenmis_yolo':          'Edited YOLO (%)',
        'manuel_eklenen':            'Manually Added (%)',
        'adet_baslik':               '🔢 Damage Region Count Summary',
        'toplam_adet':               'Total Count',
        'yolo_kisa':                 'YOLO',
        'duzenlenmis_kisa':          'Edited',
        'manuel_kisa':               'Manual',
        'bolge':                     'region(s)',
        'hasar_yok':                 '✅ No damage detected on this facade.',
        'goruntu_yok':               '📷 No image uploaded',
        'renk_anteti':               '🎨 Damage Color Legend:',
        'yogunluk':                  'Density (Heat) Map',
        'stilize':                   'Stylized Architectural Line Drawing',
        'derinlik':                  'Normal Map (Structural Damage)',
        'tespit_edildi':             'damage region(s) detected',
    },
}


_SABLON_CACHE = []


def _sablon_items():
    _SABLON_CACHE[:] = [
        ('MODERN', _m("Modern (Renkli)", "Modern (Colorful)"), "", 'NONE', 0),
        ('KURUMSAL', _m("Kurumsal (Resmî)", "Corporate (Formal)"), "", 'NONE', 1),
    ]
    return _SABLON_CACHE


class HasarRaporuProperties(PropertyGroup):
    proje_adi: StringProperty(name="Project Name", default="Building Damage Assessment")
    proje_adresi: StringProperty(name="Project Address", default="")
    bina_bilgileri: StringProperty(name="Building Info", default="")
    rapor_tarihi: StringProperty(name="Report Date", default=datetime.now().strftime("%d/%m/%Y"))
    hazirlayan: StringProperty(name="Prepared By", default="")
    cephe_sayisi: IntProperty(name="Number of Facades", default=4, min=1, max=20, update=update_cephe_listesi)
    cepheler: CollectionProperty(type=CepheItem)
    active_cephe_index: IntProperty(default=0)
    active_hasar_index: IntProperty(default=-1)

    preview_image_name: StringProperty(default="")
    active_preview_mod: StringProperty(default="")
    manuel_ekleme_modu: BoolProperty(name="Manual Add Mode", default=False)

    show_heatmap: BoolProperty(name="Heatmap", default=True)
    show_depthmap: BoolProperty(name="Normal Map (Crack/Erosion)", default=True)
    show_stylized: BoolProperty(name="Stylized Architectural Line", default=True)

    show_heatmap_labels: BoolProperty(name="Show Labels on Heatmap", default=True, update=trigger_preview_update)
    show_depthmap_damages: BoolProperty(name="Show Damages on Normal Map", default=True, update=trigger_preview_update)

    heatmap_opacity: FloatProperty(name="Heatmap Opacity", default=0.6, min=0.1, max=1.0, update=trigger_preview_update)
    stylized_opacity: FloatProperty(name="Stylized Damage Fill", default=0.6, min=0.0, max=1.0, update=trigger_preview_update,
        description="Çizgisel gösterimde hasar bölgelerinin renk dolgusu yoğunluğu (0 = yalnızca kontur, 1 = tam dolu)")
    stylized_hasar_kontur: FloatProperty(name="Stylized Damage Outline", default=2.0, min=0.5, max=6.0, update=trigger_preview_update,
        description="Çizgisel gösterimde hasar kontur çizgisinin kalınlık çarpanı")
    stylized_gurultu: FloatProperty(name="Stylized Noise Filter", default=0.5, min=0.0, max=1.0, update=trigger_preview_update,
        description="Çizgisel gösterimde küçük/dağınık gürültü çizgilerini eleme gücü. Yüksek değer daha temiz ama daha az ayrıntılı çizim verir")
    stylized_cizgi: FloatProperty(
        name="Stylized Line Weight", default=1.0, min=0.5, max=2.5,
        description="Teknik çizimdeki taş derzi / silüet çizgi kalınlığı çarpanı",
        update=trigger_preview_update)
    stylized_detay: FloatProperty(
        name="Stylized Detail", default=1.0, min=0.5, max=2.0,
        description="Çizgisel mimari görünümde taş derz/kenar detay düzeyi. Yüksek değer daha fazla taş kenarı çıkarır, düşük değer daha sade çizer",
        update=trigger_preview_update)

    show_adet_raporda: BoolProperty(name="Show Damage Count in Report", default=True)

    adet_goster_bitki: BoolProperty(name="Vegetation", default=True)
    adet_goster_catlak: BoolProperty(name="Crack", default=True)

    rapor_yazi_punto: FloatProperty(name="Body Font Size (pt)", default=11.0, min=8.0, max=16.0)
    rapor_baslik_punto: FloatProperty(name="Heading Size (pt)", default=18.0, min=12.0, max=28.0)
    rapor_kenar_bosluk_mm: FloatProperty(name="Page Margin (mm)", default=25.0, min=10.0, max=35.0)
    rapor_bolum_araligi_px: IntProperty(name="Block Spacing (px)", default=25, min=5, max=60)
    rapor_tablo_hucre_px: IntProperty(name="Table Cell Padding (px)", default=12, min=4, max=24)
    rapor_resim_genislik_mm: IntProperty(name="Image Width (mm)", default=170, min=60, max=190)
    rapor_cephe_yeni_sayfa: BoolProperty(name="Start Each Facade on New Page", default=True)

    rapor_dili: EnumProperty(
        name="Report Language",
        items=[('TR', 'Türkçe', ''), ('EN', 'English', '')],
        default='TR'
    )
    rapor_sablonu: EnumProperty(
        name="Report Template",
        items=lambda self, context: _sablon_items(),
    )
    rapor_yazi_tipi: EnumProperty(
        name="Font",
        items=[('ARIAL', 'Arial', ''), ('TIMES', 'Times New Roman', ''), ('CALIBRI', 'Calibri', '')],
        default='ARIAL'
    )

    adet_goster_ciceklenme: BoolProperty(name="Efflorescence", default=True)
    adet_goster_leke: BoolProperty(name="Stain", default=True)
    adet_goster_leke_beyaz: BoolProperty(name="White Stain", default=True)
    adet_goster_malzemekaybi: BoolProperty(name="Material Loss", default=True)
    adet_goster_yosun: BoolProperty(name="Moss", default=True)


class HASAR_UL_cephe_list(UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname):
        if self.layout_type in {'DEFAULT', 'COMPACT'}:
            row = layout.row(align=True)
            row.prop(item, "name", text="", emboss=False)
            if item.image_path_raw: row.label(text="", icon='IMAGE_DATA')
            else: row.label(text="", icon='FILE_IMAGE')
            if len(item.hasarlar) > 0: row.label(text=f"{len(item.hasarlar)}", icon='ERROR')




class HASAR_UL_hasar_list(UIList):
    bl_idname = "HASAR_UL_hasar_list"

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        props = context.scene.hasar_raporu_props

        if item.manuel_eklendi:
            row_icon = 'GREASEPENCIL'
        elif item.duzenlendi:
            row_icon = 'MODIFIER'
        else:
            row_icon = 'RADIOBUT_OFF'
        if item.secili:
            row_icon = 'CHECKMARK'

        row = layout.row(align=True)
        if item.secili:
            row.alert = True

        tip_display = hasar_display(item.tip, context)
        label_text = f"{index + 1}. {tip_display}"
        if item.manuel_eklendi:
            label_text += " [M]"
        elif item.duzenlendi:
            label_text += " [E]"

        op = row.operator("hasar.hasar_sec", text=label_text, icon=row_icon, emboss=False)
        op.cephe_index = props.active_cephe_index
        op.hasar_index = index

        op_sil = row.operator("hasar.hasar_sil", text="", icon='X', emboss=False)
        op_sil.cephe_index = props.active_cephe_index
        op_sil.hasar_index = index

    def filter_items(self, context, data, propname):
        items = getattr(data, propname)
        if self.filter_name:
            needle = self.filter_name.lower()
            flt_flags = [
                self.bitflag_filter_item if needle in f"{it.tip} {it.alt_sinif}".lower() else 0
                for it in items
            ]
        else:
            flt_flags = [self.bitflag_filter_item] * len(items)
        return flt_flags, []


class HASAR_OT_tip_degistir(bpy.types.Operator):
    bl_idname = "hasar.tip_degistir"
    bl_label = "Apply Type"
    cephe_index: IntProperty()
    hasar_index: IntProperty()

    def execute(self, context):
        props = context.scene.hasar_raporu_props
        cephe = props.cepheler[self.cephe_index]
        hasar = cephe.hasarlar[self.hasar_index]
        hasar.tip = hasar.tip_enum
        _palet_tip_ekle(context.scene, hasar.tip, ozel=True)
        hasar.duzenlendi = True
        trigger_preview_update(self, context)
        self.report({'INFO'}, _m(f"Tür güncellendi: {hasar_display(hasar.tip, context)}", f"Type updated: {hasar_display(hasar.tip, context)}"))
        return {'FINISHED'}


class HASAR_OT_cephe_goruntu_raw_yukle(bpy.types.Operator):
    bl_idname = "hasar.cephe_goruntu_raw_yukle"
    bl_label = "Select Raw Image"
    filepath: StringProperty(subtype="FILE_PATH")
    filter_glob: StringProperty(default="*.png;*.jpg;*.jpeg", options={'HIDDEN'})
    cephe_index: IntProperty()
    def execute(self, context):
        props = context.scene.hasar_raporu_props
        if 0 <= self.cephe_index < len(props.cepheler):
            props.cepheler[self.cephe_index].image_path_raw = self.filepath
        return {'FINISHED'}
    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

class HASAR_OT_cephe_goruntu_yukle(bpy.types.Operator):
    bl_idname = "hasar.cephe_goruntu_yukle"
    bl_label = "Select Labeled Image"
    filepath: StringProperty(subtype="FILE_PATH")
    filter_glob: StringProperty(default="*.png;*.jpg;*.jpeg", options={'HIDDEN'})
    cephe_index: IntProperty()
    def execute(self, context):
        props = context.scene.hasar_raporu_props
        if 0 <= self.cephe_index < len(props.cepheler):
            props.cepheler[self.cephe_index].image_path = self.filepath
        return {'FINISHED'}
    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

class HASAR_OT_yolo_json_yukle(bpy.types.Operator):
    bl_idname = "hasar.yolo_json_yukle"
    bl_label = "Load YOLO JSON"
    filepath: StringProperty(subtype="FILE_PATH")
    filter_glob: StringProperty(default="*.json", options={'HIDDEN'})
    cephe_index: IntProperty()

    def execute(self, context):
        props = context.scene.hasar_raporu_props
        if 0 <= self.cephe_index < len(props.cepheler):
            cephe = props.cepheler[self.cephe_index]
            try:
                with open(self.filepath, 'r', encoding='utf-8') as f:
                    hasar_data = json.load(f)
                cephe.hasarlar.clear()

                items = []
                if isinstance(hasar_data, list): items = hasar_data
                elif isinstance(hasar_data, dict):
                    if 'tespitler' in hasar_data: items = hasar_data['tespitler']
                    elif 'sonuclar' in hasar_data:
                        for sonuc in hasar_data['sonuclar']: items.extend(sonuc.get('tespitler', []))
                    elif 'hasarlar' in hasar_data: items = hasar_data['hasarlar']
                    else: items = [hasar_data]

                for hasar_item in items: self.add_hasar(cephe, hasar_item)
                self.report({'INFO'}, _m(f"{len(cephe.hasarlar)} hasar yüklendi", f"{len(cephe.hasarlar)} damage(s) loaded"))
            except Exception as e:
                self.report({'ERROR'}, _m(f"JSON yükleme hatası: {str(e)}", f"JSON load error: {str(e)}"))
        return {'FINISHED'}

    def add_hasar(self, cephe, hasar_data):
        norm_tip = self.normalize_hasar_tip(hasar_data.get('tip', hasar_data.get('class_name', 'bilinmeyen')))
        if norm_tip == "ignore": return

        hasar = cephe.hasarlar.add()
        hasar.tip = norm_tip
        _palet_tip_ekle(bpy.context.scene, norm_tip, ozel=True)
        _set_tip_enum(hasar)
        hasar.x = int(hasar_data.get('x', hasar_data.get('bbox', [0])[0]))
        hasar.y = int(hasar_data.get('y', hasar_data.get('bbox', [0,0])[1]))
        hasar.genislik = int(hasar_data.get('genislik', hasar_data.get('bbox', [0,0,0])[2] - hasar.x))
        hasar.yukseklik = int(hasar_data.get('yukseklik', hasar_data.get('bbox', [0,0,0,0])[3] - hasar.y))
        hasar.guven = hasar_data.get('guven', hasar_data.get('confidence', 0.0) * 100)
        hasar.ozel_notlar = hasar_data.get('ozel_notlar', '')
        hasar.alt_sinif = str(hasar_data.get('alt_sinif', '') or '')
        hasar.secili = False
        hasar.manuel_eklendi = False
        hasar.duzenlendi = False

        poly_points = hasar_data.get('poligon_noktalari', hasar_data.get('mask_points', []))
        if poly_points:
            try:
                if isinstance(poly_points, str): points = json.loads(poly_points)
                else: points = poly_points
                if points and len(points) >= 3:
                    hasar.poligon_noktalari = json.dumps(points)
                    hasar.sekil_tipi = 'polygon'
                else: hasar.sekil_tipi = 'box'
            except Exception: hasar.sekil_tipi = 'box'
        else: hasar.sekil_tipi = 'box'

    def normalize_hasar_tip(self, tip):
        tip_lower = tip.lower()
        if "graffiti" in tip_lower or "grafiti" in tip_lower or "boya" in tip_lower:
            return "ignore"
        tip_mapping = {
            "bitki": "bitki", "bitki_olusumu": "bitki", "vegetation": "bitki", "plant": "bitki",
            "çatlak": "catlak", "catlak": "catlak", "crack": "catlak",
            "çiçeklenme": "ciceklenme", "ciceklenme": "ciceklenme", "efflorescence": "ciceklenme",
            "leke": "leke", "lekelenme": "leke", "stain": "leke",
            "leke_beyaz": "leke_beyaz", "beyaz_leke": "leke_beyaz", "beyaz leke": "leke_beyaz", "white_stain": "leke_beyaz",
            "malzeme kaybı": "malzemekaybi", "malzemekaybi": "malzemekaybi", "loss": "malzemekaybi",
            "material_loss": "malzemekaybi",
            "aşınma": "malzemekaybi", "asinma": "malzemekaybi", "erosion": "malzemekaybi",
            "yosun": "yosun", "moss": "yosun"
        }
        return tip_mapping.get(tip_lower, tip_lower.replace(" ", "_").replace("-", "_"))

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

class HASAR_OT_depth_map_yukle(bpy.types.Operator):
    bl_idname = "hasar.depth_map_yukle"
    bl_label = "Load Normal Map"
    filepath: StringProperty(subtype="FILE_PATH")
    filter_glob: StringProperty(default="*.png;*.jpg;*.jpeg;*.exr", options={'HIDDEN'})
    cephe_index: IntProperty()
    def execute(self, context):
        props = context.scene.hasar_raporu_props
        if 0 <= self.cephe_index < len(props.cepheler):
            props.cepheler[self.cephe_index].depth_map_path = self.filepath
        return {'FINISHED'}
    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

class HASAR_OT_hasar_sec(bpy.types.Operator):
    bl_idname = "hasar.hasar_sec"
    bl_label = "Select and Show Damage"
    cephe_index: IntProperty()
    hasar_index: IntProperty()

    def execute(self, context):
        props = context.scene.hasar_raporu_props
        cephe = props.cepheler[self.cephe_index]
        for h in cephe.hasarlar: h.secili = False
        hasar = cephe.hasarlar[self.hasar_index]
        hasar.secili = True
        props.active_hasar_index = self.hasar_index
        _set_tip_enum(hasar)

        self.show_selected_damage(context, cephe, hasar)
        return {'FINISHED'}

    def show_selected_damage(self, context, cephe, hasar):
        if not PIL_AVAILABLE or not NUMPY_AVAILABLE:
            self.report({'ERROR'}, _bi(context, "Pillow ve numpy gerekli.", "Pillow and numpy are required."))
            return
        props = context.scene.hasar_raporu_props

        mod = props.active_preview_mod
        if not mod or mod == 'SELECTION':
            mod = 'HEATMAP'
        if mod == 'DEPTHMAP' and not cephe.depth_map_path:
            mod = 'HEATMAP'

        try:
            pil = render_preview_pil(context, cephe, mod, hasar)
            if pil is None:
                self.report({'WARNING'}, _bi(context, "Önizleme görseli oluşturulamadı (görsel yolunu kontrol edin).",
                                             "Preview image could not be created (check the image path)."))
                return
            if not props.active_preview_mod:
                props.active_preview_mod = mod
            push_preview_to_editor(context, cephe, pil)
        except Exception as e:
            import traceback; traceback.print_exc()
            self.report({'ERROR'}, _bi(context, f"Önizleme gösterilemedi: {e}", f"Preview could not be shown: {e}"))
            return
        if not _image_editor_spaces(context):
            self.report({'WARNING'}, _bi(context, "Image Editor alanı açık değil — bir alanın türünü Image Editor yapın.",
                                         "No Image Editor area is open — switch an area to Image Editor."))

class HASAR_OT_ekrandan_sec(bpy.types.Operator):
    bl_idname = "hasar.ekrandan_sec"
    bl_label = "Interactive Select from Image"

    @classmethod
    def poll(cls, context): return context.area.type == 'IMAGE_EDITOR' and context.space_data.image
    def invoke(self, context, event):
        context.window_manager.modal_handler_add(self)
        self.report({'INFO'}, _m("Ekrandan hasar seçmek için sol tık. Çıkış: ESC veya sağ tık.", "Left click to select damage from screen. ESC or Right Click to exit."))
        return {'RUNNING_MODAL'}

    def modal(self, context, event):
        if event.type == 'LEFTMOUSE' and event.value == 'PRESS':
            img = context.space_data.image
            if not img: return {'CANCELLED'}

            uv = context.region.view2d.region_to_view(event.mouse_region_x, event.mouse_region_y)
            x = int(uv[0] * img.size[0])
            y = int((1.0 - uv[1]) * img.size[1])

            props = context.scene.hasar_raporu_props
            cephe = props.cepheler[props.active_cephe_index]

            found_idx = -1
            best_area = float('inf')

            for i, hasar in enumerate(cephe.hasarlar):
                hit = False
                if hasar.sekil_tipi == 'polygon' and hasar.poligon_noktalari:
                    try:
                        pts = json.loads(hasar.poligon_noktalari)
                        coords = [(p.get('x',0), p.get('y',0)) if isinstance(p,dict) else (p[0], p[1]) for p in pts]
                        if is_point_in_polygon(x, y, coords): hit = True
                    except:
                        if hasar.x <= x <= hasar.x + hasar.genislik and hasar.y <= y <= hasar.y + hasar.yukseklik: hit = True
                else:
                    if hasar.x <= x <= hasar.x + hasar.genislik and hasar.y <= y <= hasar.y + hasar.yukseklik: hit = True

                if hit:
                    area = hasar.genislik * hasar.yukseklik
                    if area < best_area:
                        best_area = area
                        found_idx = i

            if found_idx != -1:
                bpy.ops.hasar.hasar_sec(cephe_index=props.active_cephe_index, hasar_index=found_idx)
                return {'FINISHED'}

        elif event.type in {'RIGHTMOUSE', 'ESC'}:
            self.report({'INFO'}, _m("Seçim modu iptal edildi", "Selection mode cancelled"))
            return {'CANCELLED'}

        return {'PASS_THROUGH'}

class HASAR_OT_hasar_sil(bpy.types.Operator):
    bl_idname = "hasar.hasar_sil"
    bl_label = "Delete Damage"
    cephe_index: IntProperty()
    hasar_index: IntProperty()
    def execute(self, context):
        props = context.scene.hasar_raporu_props
        cephe = props.cepheler[self.cephe_index]
        cephe.hasarlar.remove(self.hasar_index)
        props.active_hasar_index = -1
        trigger_preview_update(self, context)
        return {'FINISHED'}

class HASAR_OT_hasar_deselect(bpy.types.Operator):
    bl_idname = "hasar.hasar_deselect"
    bl_label = "Clear Selection"
    def execute(self, context):
        props = context.scene.hasar_raporu_props
        if 0 <= props.active_cephe_index < len(props.cepheler):
            for hasar in props.cepheler[props.active_cephe_index].hasarlar:
                hasar.secili = False
            props.active_hasar_index = -1
            trigger_preview_update(self, context)
        return {'FINISHED'}

class HASAR_OT_text_paste_simple(bpy.types.Operator):
    bl_idname = "hasar.text_paste_simple"
    bl_label = "Paste from Clipboard"
    target: StringProperty()
    cephe_idx: IntProperty(default=-1)

    def execute(self, context):
        clipboard = context.window_manager.clipboard
        if self.target == 'bina':
            context.scene.hasar_raporu_props.bina_bilgileri = clipboard
        elif self.target == 'not' and self.cephe_idx >= 0:
            context.scene.hasar_raporu_props.cepheler[self.cephe_idx].cephe_notu = clipboard
        self.report({'INFO'}, _m("Metin yapıştırıldı (satırlar korundu)", "Text pasted (multiline preserved)"))
        return {'FINISHED'}

class HASAR_OT_text_clear_simple(bpy.types.Operator):
    bl_idname = "hasar.text_clear_simple"
    bl_label = "Clear"
    target: StringProperty()
    cephe_idx: IntProperty(default=-1)

    def execute(self, context):
        if self.target == 'bina':
            context.scene.hasar_raporu_props.bina_bilgileri = ""
        elif self.target == 'not' and self.cephe_idx >= 0:
            context.scene.hasar_raporu_props.cepheler[self.cephe_idx].cephe_notu = ""
        self.report({'INFO'}, _m("Metin temizlendi", "Text cleared"))
        return {'FINISHED'}

class HASAR_OT_renkleri_sifirla(bpy.types.Operator):
    bl_idname = "hasar.renkleri_sifirla"
    bl_label = "Reset Colors to Default"
    def execute(self, context):
        renk_props = context.scene.hasar_renkleri
        for k, v in DEFAULT_HASAR_RENKLERI.items():
            setattr(renk_props, k, v)
        palet_esitle(context.scene)
        for it in renk_props.liste:
            if it.tip in DEFAULT_PALET:
                it.renk = DEFAULT_PALET[it.tip]
                it.ad = ""
        trigger_preview_update(self, context)
        return {'FINISHED'}


class HASAR_UL_palet(UIList):
    bl_idname = "HASAR_UL_palet"

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        n = 0
        try:
            for c in context.scene.hasar_raporu_props.cepheler:
                for h in c.hasarlar:
                    if _norm_tip(h.tip) == item.tip:
                        n += 1
        except Exception:
            pass
        row = layout.row(align=True)
        sw = row.row(align=True)
        sw.ui_units_x = 3.0
        sw.prop(item, "renk", text="")
        row.label(text=hasar_display(item.tip, context))
        row.label(text=f"{n} {t('pal_count', context)}")
        row.label(text=t('pal_custom_tag', context) if item.ozel else t('pal_default_tag', context))

    def filter_items(self, context, data, propname):
        items = getattr(data, propname)
        return [self.bitflag_filter_item] * len(items), []


class HASAR_OT_palet_esitle(bpy.types.Operator):
    bl_idname = "hasar.palet_esitle"
    bl_label = "Sync Palette"

    def execute(self, context):
        n = palet_esitle(context.scene)
        self.report({'INFO'}, f"{t('pal_synced', context)} (+{n})")
        return {'FINISHED'}


class HASAR_OT_palet_ekle(bpy.types.Operator):
    bl_idname = "hasar.palet_ekle"
    bl_label = "Add Damage Type"

    ad: StringProperty(name="Name", default="")

    def invoke(self, context, event):
        self.ad = ""
        return context.window_manager.invoke_props_dialog(self, width=320)

    def draw(self, context):
        self.layout.prop(self, "ad", text=t('pal_new_name', context))

    def execute(self, context):
        ad = self.ad.strip()
        if not ad:
            self.report({'WARNING'}, t('pal_no_name', context))
            return {'CANCELLED'}
        anahtar = _norm_tip(ad.translate(str.maketrans("ığüşöçİĞÜŞÖÇ", "igusocIGUSOC")))
        rp = context.scene.hasar_renkleri
        if _palet_item(rp, anahtar) is not None:
            self.report({'WARNING'}, t('pal_exists', context))
            return {'CANCELLED'}
        it = _palet_tip_ekle(context.scene, anahtar, ozel=True)
        if it is not None:
            it.ad = ad
            rp.liste_index = len(rp.liste) - 1
        self.report({'INFO'}, f"{t('pal_added', context)}: {ad}")
        return {'FINISHED'}


class HASAR_OT_palet_sil(bpy.types.Operator):
    bl_idname = "hasar.palet_sil"
    bl_label = "Remove Type"

    def execute(self, context):
        rp = context.scene.hasar_renkleri
        idx = rp.liste_index
        if not (0 <= idx < len(rp.liste)):
            return {'CANCELLED'}
        it = rp.liste[idx]
        if not it.ozel:
            self.report({'WARNING'}, t('pal_cant_remove_default', context))
            return {'CANCELLED'}
        try:
            for c in context.scene.hasar_raporu_props.cepheler:
                for h in c.hasarlar:
                    if _norm_tip(h.tip) == it.tip:
                        self.report({'WARNING'}, t('pal_in_use', context))
                        return {'CANCELLED'}
        except Exception:
            pass
        ad = hasar_display(it.tip, context)
        rp.liste.remove(idx)
        rp.liste_index = max(0, min(idx, len(rp.liste) - 1))
        self.report({'INFO'}, f"{t('pal_removed', context)}: {ad}")
        return {'FINISHED'}


class HASAR_OT_poligon_duzenle(bpy.types.Operator):
    bl_idname = "hasar.poligon_duzenle"
    bl_label = "Edit Polygon"
    cephe_index: IntProperty()
    hasar_index: IntProperty()
    _handle = None
    _drag_idx = None
    _points = []
    current_x: IntProperty(default=0)
    current_y: IntProperty(default=0)
    DRAG_RADIUS = 12

    @classmethod
    def poll(cls, context): return context.area.type == 'IMAGE_EDITOR' and context.space_data.image
    def invoke(self, context, event):
        props = context.scene.hasar_raporu_props
        cephe = props.cepheler[self.cephe_index]
        hasar = cephe.hasarlar[self.hasar_index]
        self._points = []
        if hasar.sekil_tipi == 'polygon' and hasar.poligon_noktalari:
            try:
                pts = json.loads(hasar.poligon_noktalari)
                for p in pts:
                    if isinstance(p, dict): self._points.append([p.get('x', 0), p.get('y', 0)])
                    elif isinstance(p, (list, tuple)) and len(p) >= 2: self._points.append([int(p[0]), int(p[1])])
            except Exception as e:
                self.report({'ERROR'}, _m(f"Poligon verisi okunamadı: {e}", f"Polygon data could not be read: {e}"))
                return {'CANCELLED'}
        else:
            x, y, w, h = hasar.x, hasar.y, hasar.genislik, hasar.yukseklik
            self._points = [[x, y], [x+w, y], [x+w, y+h], [x, y+h]]
            hasar.sekil_tipi = 'polygon'

        if len(self._points) < 3: return {'CANCELLED'}
        self._drag_idx = None
        args = (self, context)
        self._handle = bpy.types.SpaceImageEditor.draw_handler_add(self._draw_callback, args, 'WINDOW', 'POST_PIXEL')
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def _region_to_img(self, context, rx, ry):
        space = context.space_data
        img = space.image
        if not img: return None
        iw, ih = img.size
        uv = context.region.view2d.region_to_view(rx, ry)
        x = int(uv[0] * iw); y = int((1.0 - uv[1]) * ih)
        return (max(0, min(x, iw-1)), max(0, min(y, ih-1)))

    def _img_to_region(self, context, ix, iy):
        space = context.space_data
        img = space.image
        if not img: return (0, 0)
        u, v = ix / img.size[0], 1.0 - iy / img.size[1]
        return context.region.view2d.view_to_region(u, v, clip=False)

    def _nearest_point_idx(self, context, rx, ry):
        best_idx, best_dist = None, self.DRAG_RADIUS ** 2
        for i, p in enumerate(self._points):
            rx2, ry2 = self._img_to_region(context, p[0], p[1])
            d = (rx - rx2) ** 2 + (ry - ry2) ** 2
            if d < best_dist: best_dist, best_idx = d, i
        return best_idx

    def modal(self, context, event):
        context.area.tag_redraw()
        if event.type == 'MOUSEMOVE':
            self.current_x, self.current_y = event.mouse_region_x, event.mouse_region_y
            if self._drag_idx is not None:
                coord = self._region_to_img(context, event.mouse_region_x, event.mouse_region_y)
                if coord: self._points[self._drag_idx] = [coord[0], coord[1]]
            return {'RUNNING_MODAL'}
        elif event.type == 'LEFTMOUSE':
            if event.value == 'PRESS':
                idx = self._nearest_point_idx(context, event.mouse_region_x, event.mouse_region_y)
                if idx is not None: self._drag_idx = idx
                else:
                    coord = self._region_to_img(context, event.mouse_region_x, event.mouse_region_y)
                    if coord: self._points.append([coord[0], coord[1]])
            elif event.value == 'RELEASE': self._drag_idx = None
            return {'RUNNING_MODAL'}
        elif event.type == 'RIGHTMOUSE' and event.value == 'PRESS':
            if len(self._points) > 3:
                idx = self._nearest_point_idx(context, event.mouse_region_x, event.mouse_region_y)
                if idx is not None: self._points.pop(idx)
            return {'RUNNING_MODAL'}
        elif event.type in {'RET', 'NUMPAD_ENTER'} and event.value == 'PRESS': return self._save_and_finish(context)
        elif event.type == 'ESC': return self._cancel(context)
        return {'PASS_THROUGH'}

    def _save_and_finish(self, context):
        self._cleanup(context)
        hasar = context.scene.hasar_raporu_props.cepheler[self.cephe_index].hasarlar[self.hasar_index]
        hasar.poligon_noktalari = json.dumps([{'x': int(p[0]), 'y': int(p[1])} for p in self._points])
        hasar.sekil_tipi = 'polygon'
        xs, ys = [p[0] for p in self._points], [p[1] for p in self._points]
        hasar.x, hasar.y, hasar.genislik, hasar.yukseklik = min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)

        hasar.duzenlendi = True
        trigger_preview_update(self, context)
        return {'FINISHED'}

    def _cancel(self, context):
        self._cleanup(context)
        return {'CANCELLED'}

    def _cleanup(self, context):
        if self._handle:
            bpy.types.SpaceImageEditor.draw_handler_remove(self._handle, 'WINDOW')
            self._handle = None

    def _draw_callback(self, op, context):
        if not self._points: return
        shader = gpu.shader.from_builtin('UNIFORM_COLOR')
        gpu.state.blend_set('ALPHA')
        gpu.state.line_width_set(2.5)

        region_pts = [self._img_to_region(context, p[0], p[1]) for p in self._points]
        if len(region_pts) > 1:
            verts = []
            n = len(region_pts)
            for i in range(n):
                verts.append(region_pts[i]); verts.append(region_pts[(i+1) % n])
            batch = batch_for_shader(shader, 'LINES', {"pos": verts})
            shader.bind(); shader.uniform_float("color", (0.2, 0.8, 1.0, 1.0)); batch.draw(shader)

        for i, rp in enumerate(region_pts):
            rx, ry = rp
            size = 7
            verts = [(rx-size, ry-size), (rx+size, ry-size), (rx+size, ry+size), (rx-size, ry+size)]
            batch = batch_for_shader(shader, 'TRI_FAN', {"pos": verts})
            shader.bind()
            if i == self._drag_idx: shader.uniform_float("color", (1.0, 0.9, 0.0, 1.0))
            else: shader.uniform_float("color", (1.0, 1.0, 1.0, 0.9))
            batch.draw(shader)

        gpu.state.blend_set('NONE')
        gpu.state.line_width_set(1.0)


class HASAR_OT_bina_siniri_ciz(bpy.types.Operator):
    bl_idname = "hasar.bina_siniri_ciz"
    bl_label = "Draw Building Boundary"

    cephe_index: IntProperty()
    points = []
    _handle = None
    current_x: IntProperty(default=0)
    current_y: IntProperty(default=0)

    @classmethod
    def poll(cls, context):
        return context.area.type == 'IMAGE_EDITOR' and context.space_data.image

    def invoke(self, context, event):
        self.points = []
        args = (self, context)
        self._handle = bpy.types.SpaceImageEditor.draw_handler_add(
            self._draw_callback, args, 'WINDOW', 'POST_PIXEL'
        )
        context.window_manager.modal_handler_add(self)
        self.report({'INFO'}, _m("Sınır: Sol tık=nokta ekle | Sağ tık=kaydet | ESC=iptal", "Boundary: LMB=add point | RMB=save | ESC=cancel"))
        return {'RUNNING_MODAL'}

    def modal(self, context, event):
        context.area.tag_redraw()
        if event.type == 'LEFTMOUSE' and event.value == 'PRESS':
            self.points.append((event.mouse_region_x, event.mouse_region_y))
            return {'RUNNING_MODAL'}
        elif event.type == 'MOUSEMOVE':
            self.current_x, self.current_y = event.mouse_region_x, event.mouse_region_y
            return {'RUNNING_MODAL'}
        elif event.type == 'RIGHTMOUSE' and event.value == 'PRESS':
            if len(self.points) >= 3:
                return self._save(context)
            self.report({'WARNING'}, _m("En az 3 nokta gerekli!", "At least 3 points required!"))
            return {'RUNNING_MODAL'}
        elif event.type == 'ESC':
            self._cleanup(context)
            self.report({'INFO'}, _m("Sınır çizimi iptal edildi", "Boundary drawing cancelled"))
            return {'CANCELLED'}
        return {'PASS_THROUGH'}

    def _region_to_img(self, context, rx, ry):
        img = context.space_data.image
        if not img: return (0, 0)
        iw, ih = img.size
        uv = context.region.view2d.region_to_view(rx, ry)
        x = max(0, min(int(uv[0] * iw), iw - 1))
        y = max(0, min(int((1.0 - uv[1]) * ih), ih - 1))
        return (x, y)

    def _save(self, context):
        self._cleanup(context)
        props = context.scene.hasar_raporu_props
        if not (0 <= self.cephe_index < len(props.cepheler)):
            return {'CANCELLED'}
        img_pts = [self._region_to_img(context, px, py) for px, py in self.points]
        nokta_listesi = [{"x": p[0], "y": p[1]} for p in img_pts]
        props.cepheler[self.cephe_index].bina_siniri_noktalari = json.dumps(nokta_listesi)
        self.report({'INFO'}, _m(f"Sınır kaydedildi — {len(nokta_listesi)} nokta", f"Boundary saved — {len(nokta_listesi)} points"))
        trigger_preview_update(self, context)
        return {'FINISHED'}

    def _cleanup(self, context):
        if self._handle:
            bpy.types.SpaceImageEditor.draw_handler_remove(self._handle, 'WINDOW')
            self._handle = None

    def _draw_callback(self, op, context):
        if not self.points: return
        shader = gpu.shader.from_builtin('UNIFORM_COLOR')
        gpu.state.blend_set('ALPHA')
        gpu.state.line_width_set(3.0)

        if len(self.points) > 1:
            verts = []
            for i in range(len(self.points) - 1):
                verts += [self.points[i], self.points[i+1]]
            verts += [self.points[-1], (self.current_x, self.current_y)]
            if len(self.points) >= 3:
                verts += [self.points[-1], self.points[0]]
            batch = batch_for_shader(shader, 'LINES', {"pos": verts})
            shader.bind()
            shader.uniform_float("color", (1.0, 0.6, 0.0, 1.0))
            batch.draw(shader)

        for px, py in self.points:
            size = 8
            verts = [(px-size,py-size),(px+size,py-size),(px+size,py+size),(px-size,py+size)]
            batch = batch_for_shader(shader, 'TRI_FAN', {"pos": verts})
            shader.bind()
            shader.uniform_float("color", (1.0, 1.0, 0.0, 1.0))
            batch.draw(shader)

        gpu.state.blend_set('NONE')
        gpu.state.line_width_set(1.0)


class HASAR_OT_bina_siniri_temizle(bpy.types.Operator):
    bl_idname = "hasar.bina_siniri_temizle"
    bl_label = "Clear Boundary"
    cephe_index: IntProperty()

    def execute(self, context):
        props = context.scene.hasar_raporu_props
        if 0 <= self.cephe_index < len(props.cepheler):
            props.cepheler[self.cephe_index].bina_siniri_noktalari = ""
            self.report({'INFO'}, _m("Sınır temizlendi", "Boundary cleared"))
            trigger_preview_update(self, context)
        return {'FINISHED'}


class HASAR_OT_sinir_disi_temizle(bpy.types.Operator):
    bl_idname = "hasar.sinir_disi_temizle"
    bl_label = "Apply Boundary to Area Calc."
    cephe_index: IntProperty()

    def execute(self, context):
        props = context.scene.hasar_raporu_props
        if not (0 <= self.cephe_index < len(props.cepheler)):
            return {'CANCELLED'}
        cephe = props.cepheler[self.cephe_index]
        sinir_pts = parse_sinir_noktalari(cephe.bina_siniri_noktalari)
        if not sinir_pts:
            self.report({'WARNING'}, _m("Önce bina sınırını çizin!", "Draw a building boundary first!"))
            return {'CANCELLED'}
        alan = polygon_alan_hesapla(sinir_pts)
        trigger_preview_update(self, context)
        self.report({'INFO'}, _m(f"Sınır alan hesabına uygulandı — {alan:,.0f} px² ({len(sinir_pts)} nokta)", f"Boundary applied to area calc — {alan:,.0f} px² ({len(sinir_pts)} points)"))
        return {'FINISHED'}


class HASAR_OT_siniri_goster(bpy.types.Operator):
    bl_idname = "hasar.siniri_goster"
    bl_label = "Show Boundary in Preview"
    cephe_index: IntProperty()

    def execute(self, context):
        props = context.scene.hasar_raporu_props
        if not (0 <= self.cephe_index < len(props.cepheler)): return {'CANCELLED'}
        cephe = props.cepheler[self.cephe_index]
        sinir_pts = parse_sinir_noktalari(cephe.bina_siniri_noktalari)
        if not sinir_pts:
            self.report({'WARNING'}, _m("Sınır tanımlı değil", "Boundary not defined"))
            return {'CANCELLED'}
        if not props.preview_image_name or props.preview_image_name not in bpy.data.images:
            self.report({'WARNING'}, _m("Önce bir önizleme modu seçin", "Select a preview mode first"))
            return {'CANCELLED'}
        try:
            blender_img = bpy.data.images[props.preview_image_name]
            W, H = blender_img.size
            pixels = list(blender_img.pixels)

            def set_px(x, y, r, g, b):
                x = max(0, min(x, W-1))
                y = max(0, min(y, H-1))
                fy = H - 1 - y
                idx = (fy * W + x) * 4
                if idx + 3 < len(pixels):
                    pixels[idx] = r; pixels[idx+1] = g; pixels[idx+2] = b; pixels[idx+3] = 1.0

            n = len(sinir_pts)
            for i in range(n):
                x1, y1 = int(sinir_pts[i][0]), int(sinir_pts[i][1])
                x2, y2 = int(sinir_pts[(i+1)%n][0]), int(sinir_pts[(i+1)%n][1])
                steps = max(abs(x2-x1), abs(y2-y1), 1)
                for s in range(steps+1):
                    t_ = s / steps
                    px, py = int(x1 + (x2-x1)*t_), int(y1 + (y2-y1)*t_)
                    for dx in range(-2, 3):
                        for dy in range(-2, 3):
                            set_px(px+dx, py+dy, 1.0, 0.5, 0.0)

            blender_img.pixels[:] = pixels
            blender_img.update()
            for area in context.screen.areas:
                if area.type == 'IMAGE_EDITOR': area.tag_redraw()
            self.report({'INFO'}, _m("Sınır önizlemede gösterildi", "Boundary shown in preview"))
        except Exception as e:
            self.report({'ERROR'}, _m(f"Hata: {e}", f"Error: {e}"))
        return {'FINISHED'}

def count_merged_regions(h_list, sinir_pts):
    if not h_list: return 0
    if not SHAPELY_AVAILABLE:
        sayac = 0
        for h in h_list:
            if sinir_pts:
                clipped = hasar_poligonu_kirp(h, sinir_pts)
                if clipped and len(clipped) >= 3:
                    sayac += 1
            else:
                sayac += 1
        return sayac

    polys = []
    for h in h_list:
        if sinir_pts:
            clipped = hasar_poligonu_kirp(h, sinir_pts)
            if clipped and len(clipped) >= 3:
                poly = Polygon(clipped)
                if not poly.is_valid: poly = poly.buffer(0)
                polys.append(poly)
        else:
            pts = hasar_poly_pts(h)
            if pts and len(pts) >= 3:
                poly = Polygon(pts)
                if not poly.is_valid: poly = poly.buffer(0)
                polys.append(poly)

    if not polys: return 0

    try:
        merged = unary_union(polys)
        if isinstance(merged, MultiPolygon) or isinstance(merged, GeometryCollection):
            count = sum(1 for g in getattr(merged, 'geoms', []) if isinstance(g, Polygon) and not g.is_empty)
            return count
        elif isinstance(merged, Polygon) and not merged.is_empty:
            return 1
    except Exception as e:
        print(f"Region count error: {e}")
    return len(polys)


class HASAR_OT_rapor_olustur(bpy.types.Operator):
    bl_idname = "hasar.rapor_olustur"
    bl_label = "Create HTML Report"

    def execute(self, context):
        props = context.scene.hasar_raporu_props
        if not any([props.show_heatmap, props.show_depthmap, props.show_stylized]): return {'CANCELLED'}
        if len(props.cepheler) == 0: return {'CANCELLED'}

        blend_file = bpy.data.filepath
        rapor_dir = os.path.join(os.path.dirname(blend_file), "hasar_raporlari") if blend_file else os.path.join(os.path.expanduser("~"), "hasar_raporlari")
        if not os.path.exists(rapor_dir): os.makedirs(rapor_dir)

        html_path = os.path.join(rapor_dir, f"hasar_raporu_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html")
        self.create_html_report(html_path, props, context)

        import webbrowser
        webbrowser.open(f"file://{html_path}")
        return {'FINISHED'}

    def create_html_report(self, html_path, props, context):
        try:
            palet_esitle(context.scene)
        except Exception:
            pass
        i18n = REPORT_I18N.get(props.rapor_dili, REPORT_I18N['TR'])

        bina_bilgileri_html = ""
        if props.bina_bilgileri.strip():
            bina_bilgileri_formatli = props.bina_bilgileri.replace('\n', '<br>')
            bina_bilgileri_html = (
                f'<tr><td colspan="2" style="padding-top: 20px;">'
                f'<div class="bina-bilgileri-detay"><strong>{i18n["bina_detayli"]}:</strong>'
                f'<br>{bina_bilgileri_formatli}</div></td></tr>'
            )

        font_map = {
            'ARIAL':   'Arial, Helvetica, sans-serif',
            'TIMES':   '"Times New Roman", Times, serif',
            'CALIBRI': 'Calibri, "Segoe UI", Arial, sans-serif',
        }
        font_css = font_map.get(props.rapor_yazi_tipi, 'Arial, Helvetica, sans-serif')

        if props.rapor_sablonu == 'KURUMSAL':
            template_specific_css = """
                body { background: #ffffff; color: #000; }
                .container { box-shadow: none; border: 1px solid #ccc; background: #fff; }
                h1 { color: #000; border-bottom: 3px double #000; letter-spacing: 3px;
                     font-weight: bold; text-transform: uppercase; }
                h2 { color: #000; border-bottom: 1.5px solid #000; font-weight: bold;
                     text-transform: uppercase; letter-spacing: 1px; }
                h3 { color: #000; font-weight: bold; }
                .proje-bilgileri { background: #ffffff; border: 1px solid #000;
                                   border-left: none; border-radius: 0; }
                .proje-bilgileri td { border-bottom: 1px solid #999; }
                .proje-bilgileri td:first-child { background: #f0f0f0; color: #000; }
                .bina-bilgileri-detay { background: #ffffff; border-left: 3px solid #333;
                                        border-radius: 0; color: #000; }
                .harita-modu-baslik { background: #222; color: #fff; border-radius: 0;
                                      letter-spacing: 1px; }
                .alan-ozet { background: #f5f5f5; border-left: 3px solid #333; color: #000; }
                .ozet-tablo { box-shadow: none; border: 1px solid #000; }
                .ozet-tablo th { background: #333; color: #fff; border: 1px solid #666; }
                .ozet-tablo td { border: 1px solid #999; }
                .renk-anteti { background: #fff; border: 1px solid #999; border-radius: 0; }
                .renk-item { background: #fff; border: 1px solid #ccc; border-radius: 0;
                             box-shadow: none; color: #000; }
                .manuel-bilgi { background: #f5f5f5; border: 1px solid #999; }
            """
        else:
            template_specific_css = "/* modern */"

        html_template = """<!DOCTYPE html>
<html lang="{rapor_lang}">
<head>
    <meta charset="UTF-8">
    <title>{rapor_baslik} - {proje_adi}</title>
    <style id="sayfa-style">@page {{ size: A4; margin: {rapor_kenar_bosluk_mm}mm; }}</style>
    <style>
        :root {{
            --base-pt: {rapor_yazi_punto}pt;
            --heading-pt: {rapor_baslik_punto}pt;
            --font-family: {font_css};
            --page-margin: {rapor_kenar_bosluk_mm}mm;
            --gap: {rapor_bolum_araligi_px}px;
            --cellpad: {rapor_tablo_hucre_px}px;
            --img-width: {rapor_resim_mm}mm;
        }}
        html {{ font-size: var(--base-pt); }}
        * {{ -webkit-print-color-adjust: exact !important;
             print-color-adjust: exact !important;
             color-adjust: exact !important; }}
        @media print {{
            .no-print {{ display: none; }}
            .page-break {{ page-break-after: always; }}
            body {{ background: white; margin: 0; padding: 0; }}
            .container {{ padding: 0; box-shadow: none; max-width: none; }}
        }}
        body.sayfa-kirilma-kapali .page-break {{ page-break-after: auto !important; }}
        body {{ font-family: var(--font-family); margin: 0; padding: 0;
                background: #f4f4f4; color: #1f4788; }}
        .container {{ background: white; padding: var(--page-margin);
                      box-shadow: 0 0 10px rgba(0,0,0,0.1); max-width: 210mm; margin: 0 auto; }}
        h1 {{ color: #1f4788; text-align: center; font-size: 2rem;
              text-transform: uppercase; margin-bottom: 30px;
              border-bottom: 3px solid #1f4788; padding-bottom: 15px; }}
        h2 {{ color: #1f4788; font-size: 1.5rem; border-bottom: 2px solid #1f4788;
              padding-bottom: 8px; margin-top: calc(var(--gap) * 1.6); }}
        h3 {{ color: #1f4788; font-size: 1.125rem; margin-top: var(--gap); }}
        .proje-bilgileri {{ background: #f8f9fa; padding: var(--gap); border-radius: 8px;
                            margin-bottom: calc(var(--gap) * 1.2); border-left: 5px solid #1f4788; }}
        .proje-bilgileri table {{ width: 100%; border-collapse: collapse; }}
        .proje-bilgileri td {{ padding: var(--cellpad); border-bottom: 1px solid #ddd;
                               font-size: 0.9375rem; }}
        .proje-bilgileri td:first-child {{ font-weight: bold; width: 25%; background: #e9ecef; }}
        .bina-bilgileri-detay {{ background: #e7f3ff; padding: calc(var(--gap) * 0.6);
                                 border-radius: 5px; margin: calc(var(--gap) * 0.4) 0;
                                 border-left: 4px solid #1f4788; white-space: pre-line;
                                 font-size: 0.875rem; line-height: 1.5; }}
        .cephe-section {{ margin-bottom: calc(var(--gap) * 2); }}
        .harita-modu-baslik {{ background: #1f4788; color: white;
                               padding: calc(var(--cellpad) * 0.8) calc(var(--gap) * 0.8);
                               margin: var(--gap) 0 calc(var(--gap) * 0.6) 0;
                               border-radius: 5px; font-size: var(--heading-pt);
                               font-weight: bold;
                               page-break-after: avoid !important;
                               break-after: avoid !important; }}
        .mod-blok {{ page-break-inside: avoid !important;
                     break-inside: avoid !important;
                     display: block; }}
        .cephe-ust-grup {{ page-break-inside: avoid !important;
                           break-inside: avoid !important;
                           display: block; }}
        .tablo-blok {{ page-break-inside: avoid !important;
                       break-inside: avoid !important;
                       display: block;
                       margin-top: var(--gap); }}
        .tablo-blok h3 {{ page-break-after: avoid !important;
                          break-after: avoid !important;
                          margin-bottom: calc(var(--gap) * 0.4); }}
        .cephe-image-container {{ text-align: center; margin: calc(var(--gap) * 0.8) 0;
                                  page-break-inside: avoid; }}
        .cephe-image {{ max-width: var(--img-width) !important; width: 100% !important;
                        height: auto !important; border: 1px solid #ddd;
                        box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
        .renk-anteti {{ background: #f8f9fa; border: 2px solid #ddd; border-radius: 8px;
                        padding: var(--gap); margin: calc(var(--gap) * 0.8) 0;
                        display: flex; flex-wrap: wrap; gap: 15px;
                        justify-content: center; page-break-inside: avoid; }}
        .renk-item {{ display: flex; align-items: center; gap: 10px; background: white;
                      padding: calc(var(--cellpad) * 0.8) var(--cellpad);
                      border-radius: 25px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                      font-size: 0.875rem; font-weight: bold; }}
        .renk-kutusu {{ width: 25px; height: 25px; flex-shrink: 0;
                        display: inline-block; line-height: 0; }}
        .ozet-tablo {{ width: 100%; border-collapse: collapse;
                       margin-top: calc(var(--gap) * 0.6);
                       margin-bottom: var(--gap);
                       box-shadow: 0 1px 3px rgba(0,0,0,0.1);
                       font-size: 0.875rem; text-align: center;
                       page-break-inside: avoid; }}
        .ozet-tablo th, .ozet-tablo td {{ padding: var(--cellpad); border: 1px solid #ddd; }}
        .ozet-tablo th {{ background: #f8f9fa; font-weight: bold; color: #1f4788; }}
        .alan-ozet {{ background: #e2e3e5; color: #383d41; border-left: 4px solid #6c757d;
                      padding: calc(var(--gap) * 0.6); font-size: 0.9375rem;
                      font-weight: bold; margin-bottom: var(--gap);
                      border-radius: 4px; page-break-inside: avoid; }}
        .manuel-bilgi {{ padding: calc(var(--gap) * 0.4); margin: calc(var(--gap) * 0.4) 0;
                         font-size: 0.875rem; border-radius: 4px; line-height: 1.4;
                         page-break-inside: avoid; }}

        {template_specific_css}

        #ayar-paneli {{ position: fixed; top: 0; right: 0; width: 280px; background: #22314a;
                        color: white; font-size: 13px; padding: 14px 16px;
                        box-shadow: -2px 0 10px rgba(0,0,0,0.25); z-index: 1000;
                        max-height: 100vh; overflow-y: auto; }}
        #ayar-paneli .ayar-baslik {{ font-weight: bold; cursor: pointer;
                                      margin-bottom: 10px; font-size: 14px; }}
        #ayar-paneli label {{ display: block; margin: 10px 0 4px 0; }}
        #ayar-paneli input[type="range"],
        #ayar-paneli select {{ width: 100%; }}
        #ayar-paneli select {{ padding: 4px; background: #fff; color: #000; border: none;
                               border-radius: 3px; }}
        #ayar-paneli .ayar-checkbox {{ display: flex; align-items: center; gap: 8px;
                                       margin-top: 14px; }}
        #ayar-paneli .ayar-checkbox input {{ width: auto; }}
        #ayar-paneli .ayar-butonlar {{ display: flex; gap: 8px; margin-top: 16px; }}
        #ayar-paneli button {{ flex: 1; background: #1f4788; color: white; border: none;
                               border-radius: 4px; padding: 8px; cursor: pointer;
                               font-size: 13px; }}
        #ayar-paneli button:hover {{ background: #2a5aa8; }}
        #ayar-govde.kapali {{ display: none; }}
    </style>
</head>
<body class="{sayfa_kirilma_baslangic_class}">
    {ayar_paneli_html}
    <div class="container">
        <h1>{rapor_baslik}</h1>
        <div class="proje-bilgileri">
            <table>
                <tr><td>{proje_adi_lbl}:</td><td>{proje_adi}</td></tr>
                <tr><td>{proje_adresi_lbl}:</td><td>{proje_adresi}</td></tr>
                <tr><td>{rapor_tarihi_lbl}:</td><td>{rapor_tarihi}</td></tr>
                <tr><td>{hazirlayan_lbl}:</td><td>{hazirlayan}</td></tr>
                <tr><td>{incelenen_cephe_lbl}:</td><td>{cephe_sayisi}</td></tr>
            </table>
            {bina_bilgileri_html}
        </div>

        {cephe_sections}

    </div>
</body>
</html>"""

        secili_modlar = []
        if props.show_heatmap:  secili_modlar.append(i18n['yogunluk'])
        if props.show_stylized: secili_modlar.append(i18n['stilize'])
        if props.show_depthmap: secili_modlar.append(i18n['derinlik'])
        secili_modlar_text = ", ".join(secili_modlar) if secili_modlar else "-"

        cephe_sections = ""

        def is_type_enabled(tip):
            t_ = tip.lower().replace("-", "_").replace(" ", "_")
            return getattr(props, f"adet_goster_{t_}", True)

        gecerli_cepheler = [c for c in props.cepheler if c.name]

        for cephe_idx, cephe in enumerate(gecerli_cepheler):
            img_path_for_alan = cephe.image_path_raw if cephe.image_path_raw else cephe.image_path
            genel_ozet, yolo_ozet, duzenlenmis_ozet, manuel_ozet = sinif_hasar_ozet_hesapla(
                cephe, img_path_for_alan
            )

            son_cephe_mi = (cephe_idx == len(gecerli_cepheler) - 1)
            section_class = "cephe-section"
            if props.rapor_cephe_yeni_sayfa and not son_cephe_mi:
                section_class += " page-break"

            section_parts = []
            h2_html = f'<h2>🏛️ {cephe.name}</h2>'

            if cephe.cephe_notu.strip():
                not_formatli = cephe.cephe_notu.replace('\n', '<br>')
                section_parts.append(
                    f'<div class="manuel-bilgi" style="background:#e8f4f8; '
                    f'border:1px solid #b8daff; color:#004085;">'
                    f'<strong>📝 {i18n["yazar_notu"]}:</strong><br>{not_formatli}</div>'
                )

            if cephe.image_path_raw or cephe.image_path:
                mod_gorselleri = []
                if props.show_heatmap and len(cephe.hasarlar) > 0:
                    heatmap_img = build_annotated_image_base64(cephe, cephe.hasarlar, 'HEATMAP', context)
                    if heatmap_img: mod_gorselleri.append((i18n['yogunluk'], heatmap_img))
                if props.show_stylized and (cephe.image_path_raw or cephe.image_path):
                    stylized_img = build_annotated_image_base64(cephe, cephe.hasarlar, 'STYLIZED', context)
                    if stylized_img: mod_gorselleri.append((i18n['stilize'], stylized_img))
                if props.show_depthmap and cephe.depth_map_path and len(cephe.hasarlar) > 0:
                    depthmap_img = build_annotated_image_base64(cephe, cephe.hasarlar, 'DEPTHMAP', context)
                    if depthmap_img: mod_gorselleri.append((i18n['derinlik'], depthmap_img))

                for mod_adi, img_src in mod_gorselleri:
                    section_parts.append(
                        f'<div class="mod-blok">'
                        f'  <div class="harita-modu-baslik">🔍 {mod_adi}</div>'
                        f'  <div class="cephe-image-container">'
                        f'    <img src="{img_src}" alt="{cephe.name} - {mod_adi}" class="cephe-image">'
                        f'  </div>'
                        f'</div>'
                    )

                if len(cephe.hasarlar) > 0:
                    hasar_tipleri = list(set([h.tip for h in cephe.hasarlar]))
                    renk_html = (
                        f'<div class="renk-anteti">'
                        f'<strong style="width:100%; text-align:center; margin-bottom:15px; '
                        f'display:block; font-size:16px;">{i18n["renk_anteti"]}</strong>'
                    )
                    for tip in hasar_tipleri:
                        color = get_hasar_rengi(tip, context)
                        hex_c = f'#{color[0]:02x}{color[1]:02x}{color[2]:02x}'
                        tip_display = hasar_display(tip, context)
                        renk_html += (
                            f'<div class="renk-item"><div class="renk-kutusu">'
                            f'<svg width="25" height="25" viewBox="0 0 25 25">'
                            f'<rect x="1" y="1" width="23" height="23" rx="4" '
                            f'fill="{hex_c}" stroke="#333" stroke-width="2"/></svg>'
                            f'</div><span>{tip_display}</span></div>'
                        )
                    renk_html += '</div>'
                    section_parts.append(renk_html)

                    # Düzenlenmiş (YOLO'dan sonra elle değiştirilmiş) etiket yoksa
                    # 'Düzenlenmiş' sütunu tablolardan tamamen çıkarılır.
                    duz_var = any(h.duzenlendi and not h.manuel_eklendi for h in cephe.hasarlar)

                    if genel_ozet:
                        t_html = '<div class="tablo-blok">'
                        t_html += f'<h3>{i18n["cephe_geneli_ozet"]}</h3>'
                        t_html += '<table class="ozet-tablo">'
                        t_html += (
                            f'<tr>'
                            f'<th style="text-align:left;">{i18n["hasar_tipi"]}</th>'
                            f'<th>{i18n["toplam_alan"]}</th>'
                            f'<th>{i18n["yapay_zeka_yolo"]}</th>'
                            + (f'<th>{i18n["duzenlenmis_yolo"]}</th>' if duz_var else '') +
                            f'<th>{i18n["manuel_eklenen"]}</th>'
                            f'</tr>'
                        )
                        for tip in sorted(genel_ozet.keys()):
                            tip_display = hasar_display(tip, context)
                            t_html += (
                                f"<tr><td style='text-align:left;'><strong>{tip_display}</strong></td>"
                                f"<td>%{format_yuzde(genel_ozet.get(tip, 0.0))}</td>"
                                f"<td>%{format_yuzde(yolo_ozet.get(tip, 0.0))}</td>"
                                + (f"<td>%{format_yuzde(duzenlenmis_ozet.get(tip, 0.0))}</td>" if duz_var else '') +
                                f"<td>%{format_yuzde(manuel_ozet.get(tip, 0.0))}</td></tr>"
                            )
                        t_html += '</table></div>'
                        section_parts.append(t_html)

                    if props.show_adet_raporda:
                        a_html = '<div class="tablo-blok">'
                        a_html += f'<h3>{i18n["adet_baslik"]}</h3>'
                        a_html += '<table class="ozet-tablo">'
                        a_html += (
                            f'<tr><th style="text-align:left;">{i18n["hasar_tipi"]}</th>'
                            f'<th>{i18n["toplam_adet"]}</th>'
                            f'<th>{i18n["yolo_kisa"]}</th>'
                            + (f'<th>{i18n["duzenlenmis_kisa"]}</th>' if duz_var else '') +
                            f'<th>{i18n["manuel_kisa"]}</th></tr>'
                        )

                        adet_cumleler = []
                        sinir_pts = parse_sinir_noktalari(cephe.bina_siniri_noktalari)

                        for tip in sorted(genel_ozet.keys()):
                            if not is_type_enabled(tip):
                                continue
                            tip_display = hasar_display(tip, context)
                            ht_all = [h for h in cephe.hasarlar if h.tip == tip]
                            ht_yolo = [h for h in ht_all if not h.manuel_eklendi and not h.duzenlendi]
                            ht_duz  = [h for h in ht_all if not h.manuel_eklendi and h.duzenlendi]
                            ht_man  = [h for h in ht_all if h.manuel_eklendi]

                            toplam_adet = count_merged_regions(ht_all, sinir_pts)
                            yolo_adet   = count_merged_regions(ht_yolo, sinir_pts)
                            duz_adet    = count_merged_regions(ht_duz, sinir_pts)
                            man_adet    = count_merged_regions(ht_man, sinir_pts)

                            if toplam_adet > 0:
                                a_html += (
                                    f"<tr><td style='text-align:left;'><strong>{tip_display}</strong></td>"
                                    f"<td>{toplam_adet} {i18n['bolge']}</td>"
                                    f"<td>{yolo_adet}</td>"
                                    + (f"<td>{duz_adet}</td>" if duz_var else '') +
                                    f"<td>{man_adet}</td></tr>"
                                )
                                adet_cumleler.append(
                                    f"<strong>{tip_display}</strong> {toplam_adet} {i18n['tespit_edildi']}"
                                )

                        a_html += '</table>'
                        if adet_cumleler:
                            a_html += (
                                f'<div class="alan-ozet" style="margin-top:8px;">📋 '
                                f'{"; ".join(adet_cumleler)}.</div>'
                            )
                        a_html += '</div>'
                        section_parts.append(a_html)

            else:
                section_parts.append(
                    '<div style="background:#f8f9fa; padding:40px; text-align:center; '
                    'color:#666; border:2px dashed #ddd; margin:20px 0; border-radius:8px;">'
                    f'{i18n["goruntu_yok"]}</div>'
                )

            if len(cephe.hasarlar) == 0:
                section_parts.append(
                    '<div style="background:#e7f3ff; padding:20px; text-align:center; '
                    'color:#0066cc; border-radius:8px; margin:20px 0;">'
                    f'{i18n["hasar_yok"]}</div>'
                )

            INLINE_AVOID = "page-break-inside: avoid; break-inside: avoid; display: block;"

            if len(section_parts) >= 1:
                html = f'<div class="{section_class}">'
                html += (
                    f'<div class="cephe-ust-grup" style="{INLINE_AVOID}">'
                    f'{h2_html}{section_parts[0]}</div>'
                )
                for p in section_parts[1:]:
                    html += p
                html += '</div>'
            else:
                html = f'<div class="{section_class}">{h2_html}</div>'

            cephe_sections += html

        ayar_paneli_html = self.build_ayar_paneli_html(props, i18n)
        sayfa_kirilma_baslangic_class = "" if props.rapor_cephe_yeni_sayfa else "sayfa-kirilma-kapali"

        html_content = html_template.format(
            rapor_lang=props.rapor_dili.lower(),
            rapor_baslik=i18n['rapor_baslik'],
            proje_adi_lbl=i18n['proje_adi'],
            proje_adresi_lbl=i18n['proje_adresi'],
            rapor_tarihi_lbl=i18n['rapor_tarihi'],
            hazirlayan_lbl=i18n['hazirlayan'],
            incelenen_cephe_lbl=i18n['incelenen_cephe'],
            proje_adi=props.proje_adi,
            proje_adresi=props.proje_adresi,
            bina_bilgileri_html=bina_bilgileri_html,
            rapor_tarihi=props.rapor_tarihi,
            hazirlayan=props.hazirlayan,
            cephe_sayisi=len(props.cepheler),
            secili_modlar=secili_modlar_text,
            cephe_sections=cephe_sections,
            rapor_yazi_punto=self._fmt_num(props.rapor_yazi_punto),
            rapor_baslik_punto=self._fmt_num(props.rapor_baslik_punto),
            rapor_kenar_bosluk_mm=self._fmt_num(props.rapor_kenar_bosluk_mm),
            rapor_bolum_araligi_px=props.rapor_bolum_araligi_px,
            rapor_tablo_hucre_px=props.rapor_tablo_hucre_px,
            rapor_resim_mm=props.rapor_resim_genislik_mm,
            sayfa_kirilma_baslangic_class=sayfa_kirilma_baslangic_class,
            ayar_paneli_html=ayar_paneli_html,
            font_css=font_css,
            template_specific_css=template_specific_css,
        )

        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_content)

    def build_ayar_paneli_html(self, props, i18n):
        font_selected_arial   = "selected" if props.rapor_yazi_tipi == 'ARIAL'   else ""
        font_selected_times   = "selected" if props.rapor_yazi_tipi == 'TIMES'   else ""
        font_selected_calibri = "selected" if props.rapor_yazi_tipi == 'CALIBRI' else ""

        L = {
            'TR': {
                'panel_baslik': '⚙️ Görünüm Ayarları (canlı önizleme)',
                'punto': 'Punto',
                'baslik_punto': 'Başlık Puntosu',
                'font': 'Yazı Tipi',
                'margin': 'Kenar Boşluğu',
                'gap': 'Öğeler Arası Boşluk',
                'cellpad': 'Tablo Hücre Boşluğu',
                'imgw': 'Görsel Genişliği',
                'yenisayfa': 'Her cephe için yeni sayfa başlat',
                'sifirla': 'Sıfırla',
                'pdf': '📄 PDF Kaydet',
            },
            'EN': {
                'panel_baslik': '⚙️ Display Settings (live preview)',
                'punto': 'Body font size',
                'baslik_punto': 'Heading size',
                'font': 'Font family',
                'margin': 'Page margin',
                'gap': 'Block spacing',
                'cellpad': 'Table cell padding',
                'imgw': 'Image width',
                'yenisayfa': 'Start each facade on a new page',
                'sifirla': 'Reset',
                'pdf': '📄 Save as PDF',
            },
        }.get(props.rapor_dili, None)
        if L is None:
            L = {
                'panel_baslik': '⚙️', 'punto': 'pt', 'baslik_punto': 'h-pt',
                'font': 'font', 'margin': 'margin', 'gap': 'gap',
                'cellpad': 'cellpad', 'imgw': 'imgw',
                'yenisayfa': 'new page', 'sifirla': 'Reset', 'pdf': 'PDF',
            }

        panel = """
<div id="ayar-paneli" class="no-print">
    <div class="ayar-baslik" onclick="toggleAyarPaneli()">__PANEL_BASLIK__ ▾</div>
    <div id="ayar-govde">
        <label>__L_PUNTO__: <span id="v-pt">__D_PT__</span>pt
            <input type="range" id="girdi-pt" min="8" max="16" step="0.5" value="__D_PT__" oninput="ayarGuncelle('pt', this.value)">
        </label>
        <label>__L_BASLIK__: <span id="v-hpt">__D_HPT__</span>pt
            <input type="range" id="girdi-hpt" min="12" max="28" step="0.5" value="__D_HPT__" oninput="ayarGuncelle('hpt', this.value)">
        </label>
        <label>__L_FONT__:
            <select id="girdi-font" onchange="ayarGuncelle('font', this.value)">
                <option value="Arial, Helvetica, sans-serif" __SEL_ARIAL__>Arial</option>
                <option value="&quot;Times New Roman&quot;, Times, serif" __SEL_TIMES__>Times New Roman</option>
                <option value="Calibri, &quot;Segoe UI&quot;, Arial, sans-serif" __SEL_CALIBRI__>Calibri</option>
            </select>
        </label>
        <label>__L_MARGIN__: <span id="v-margin">__D_MARGIN__</span>mm
            <input type="range" id="girdi-margin" min="10" max="35" step="1" value="__D_MARGIN__" oninput="ayarGuncelle('margin', this.value)">
        </label>
        <label>__L_GAP__: <span id="v-gap">__D_GAP__</span>px
            <input type="range" id="girdi-gap" min="5" max="60" step="1" value="__D_GAP__" oninput="ayarGuncelle('gap', this.value)">
        </label>
        <label>__L_CELLPAD__: <span id="v-cellpad">__D_CELLPAD__</span>px
            <input type="range" id="girdi-cellpad" min="4" max="24" step="1" value="__D_CELLPAD__" oninput="ayarGuncelle('cellpad', this.value)">
        </label>
        <label>__L_IMGW__: <span id="v-imgw">__D_IMGW__</span>mm
            <input type="range" id="girdi-imgw" min="60" max="190" step="5" value="__D_IMGW__" oninput="ayarGuncelle('imgw', this.value)">
        </label>
        <label class="ayar-checkbox">
            <input type="checkbox" id="c-yenisayfa" __YENISAYFA_CHECKED__ onchange="sayfaKirilmaToggle(this.checked)">
            __L_YENISAYFA__
        </label>
        <div class="ayar-butonlar">
            <button type="button" onclick="ayarSifirla()">__L_SIFIRLA__</button>
            <button type="button" onclick="window.print()">__L_PDF__</button>
        </div>
    </div>
</div>
<script>
    var RAPOR_VARSAYILAN = {
        pt: __D_PT__, hpt: __D_HPT__,
        margin: __D_MARGIN__, gap: __D_GAP__,
        cellpad: __D_CELLPAD__, imgw: __D_IMGW__,
        font: "__D_FONT__"
    };

    function ayarGuncelle(anahtar, deger) {
        var kok = document.documentElement.style;
        var span = document.getElementById('v-' + anahtar);
        if (span) span.textContent = deger;
        if (anahtar === 'pt')  kok.setProperty('--base-pt', deger + 'pt');
        if (anahtar === 'hpt') kok.setProperty('--heading-pt', deger + 'pt');
        if (anahtar === 'font') kok.setProperty('--font-family', deger);
        if (anahtar === 'margin') {
            kok.setProperty('--page-margin', deger + 'mm');
            var sayfaStil = document.getElementById('sayfa-style');
            if (sayfaStil) sayfaStil.textContent = '@page { size: A4; margin: ' + deger + 'mm; }';
        }
        if (anahtar === 'gap')     kok.setProperty('--gap', deger + 'px');
        if (anahtar === 'cellpad') kok.setProperty('--cellpad', deger + 'px');
        if (anahtar === 'imgw')    kok.setProperty('--img-width', deger + 'mm');
    }

    function sayfaKirilmaToggle(acik) {
        document.body.classList.toggle('sayfa-kirilma-kapali', !acik);
    }

    function ayarSifirla() {
        for (var k in RAPOR_VARSAYILAN) {
            var v = RAPOR_VARSAYILAN[k];
            var g = document.getElementById('girdi-' + k);
            if (g) g.value = v;
            ayarGuncelle(k, v);
        }
        var kutu = document.getElementById('c-yenisayfa');
        if (kutu) { kutu.checked = true; sayfaKirilmaToggle(true); }
    }

    function toggleAyarPaneli() {
        document.getElementById('ayar-govde').classList.toggle('kapali');
    }
</script>
"""
        degerler = {
            "__PANEL_BASLIK__": L['panel_baslik'],
            "__L_PUNTO__":      L['punto'],
            "__L_BASLIK__":     L['baslik_punto'],
            "__L_FONT__":       L['font'],
            "__L_MARGIN__":     L['margin'],
            "__L_GAP__":        L['gap'],
            "__L_CELLPAD__":    L['cellpad'],
            "__L_IMGW__":       L['imgw'],
            "__L_YENISAYFA__":  L['yenisayfa'],
            "__L_SIFIRLA__":    L['sifirla'],
            "__L_PDF__":        L['pdf'],
            "__D_PT__":      self._fmt_num(props.rapor_yazi_punto),
            "__D_HPT__":     self._fmt_num(props.rapor_baslik_punto),
            "__D_MARGIN__":  self._fmt_num(props.rapor_kenar_bosluk_mm),
            "__D_GAP__":     str(props.rapor_bolum_araligi_px),
            "__D_CELLPAD__": str(props.rapor_tablo_hucre_px),
            "__D_IMGW__":    str(props.rapor_resim_genislik_mm),
            "__YENISAYFA_CHECKED__": "checked" if props.rapor_cephe_yeni_sayfa else "",
            "__SEL_ARIAL__":   font_selected_arial,
            "__SEL_TIMES__":   font_selected_times,
            "__SEL_CALIBRI__": font_selected_calibri,
            "__D_FONT__": {
                'ARIAL':   'Arial, Helvetica, sans-serif',
                'TIMES':   '"Times New Roman", Times, serif',
                'CALIBRI': 'Calibri, "Segoe UI", Arial, sans-serif',
            }.get(props.rapor_yazi_tipi, 'Arial, Helvetica, sans-serif'),
        }
        for token in sorted(degerler.keys(), key=len, reverse=True):
            panel = panel.replace(token, degerler[token])
        return panel

    @staticmethod
    def _fmt_num(deger):
        return f"{deger:g}"


class HASAR_OT_canli_onizleme(bpy.types.Operator):
    bl_idname = "hasar.canli_onizleme"
    bl_label = "Live Preview"

    mod: EnumProperty(
        items=[
            ('HEATMAP', 'Heatmap', ''), ('STYLIZED', 'Stylized', ''),
            ('DEPTHMAP', 'Normal Map', ''), ('ORIGINAL', 'Original', ''),
        ]
    )

    def execute(self, context):
        props = context.scene.hasar_raporu_props
        if props.active_cephe_index >= len(props.cepheler):
            self.report({'WARNING'}, _bi(context, "Önce bir cephe seçin.", "Select a facade first."))
            return {'CANCELLED'}
        cephe = props.cepheler[props.active_cephe_index]

        if self.mod == 'DEPTHMAP' and not cephe.depth_map_path:
            self.report({'WARNING'}, _bi(context, "Bu cephe için normal haritası yüklenmemiş.", "No normal map loaded for this facade."))
            return {'CANCELLED'}
        if not (cephe.image_path or cephe.image_path_raw):
            self.report({'WARNING'}, _bi(context, "Bu cephe için görsel yüklenmemiş.", "No image loaded for this facade."))
            return {'CANCELLED'}
        if not PIL_AVAILABLE or not NUMPY_AVAILABLE:
            self.report({'ERROR'}, _bi(context, "Pillow ve numpy gerekli.", "Pillow and numpy are required."))
            return {'CANCELLED'}

        # Odaklanılan (seçili) hasar varsa, mod değişse de görselde işaretli kalsın
        try:
            pil = render_preview_pil(context, cephe, self.mod, get_selected_hasar(cephe))
        except Exception as e:
            import traceback; traceback.print_exc()
            self.report({'ERROR'}, _bi(context, f"Önizleme üretilemedi: {e}", f"Preview could not be generated: {e}"))
            return {'CANCELLED'}
        if pil is None:
            self.report({'ERROR'}, _bi(context, "Önizleme görseli oluşturulamadı (görsel yolunu ve konsolu kontrol edin).",
                                       "Preview image could not be created (check the image path and the console)."))
            return {'CANCELLED'}

        props.active_preview_mod = self.mod
        try:
            push_preview_to_editor(context, cephe, pil)
        except Exception as e:
            import traceback; traceback.print_exc()
            self.report({'ERROR'}, _bi(context, f"Görsel Image Editor'e aktarılamadı: {e}", f"Could not send the image to the Image Editor: {e}"))
            return {'CANCELLED'}
        if not _image_editor_spaces(context):
            self.report({'WARNING'}, _bi(context, "Image Editor alanı açık değil — bir alanın türünü Image Editor yapın.",
                                         "No Image Editor area is open — switch an area to Image Editor."))
        return {'FINISHED'}

class HASAR_OT_interaktif_manuel_ekle(bpy.types.Operator):
    bl_idname = "hasar.interaktif_manuel_ekle"
    bl_label = "Draw Box"
    start_x: IntProperty(default=0)
    start_y: IntProperty(default=0)
    current_x: IntProperty(default=0)
    current_y: IntProperty(default=0)
    drawing: BoolProperty(default=False)
    _handle = None

    @classmethod
    def poll(cls, context): return context.area.type == 'IMAGE_EDITOR' and context.space_data.image
    def invoke(self, context, event):
        context.window_manager.modal_handler_add(self)
        args = (self, context)
        self._handle = bpy.types.SpaceImageEditor.draw_handler_add(self.draw_callback, args, 'WINDOW', 'POST_PIXEL')
        context.scene.hasar_interaktif_mod = True
        context.scene.hasar_sekil_tipi = 'box'
        return {'RUNNING_MODAL'}
    def modal(self, context, event):
        context.area.tag_redraw()
        if event.type == 'LEFTMOUSE' and event.value == 'PRESS':
            self.start_x = self.current_x = event.mouse_region_x
            self.start_y = self.current_y = event.mouse_region_y
            self.drawing = True
            return {'RUNNING_MODAL'}
        elif event.type == 'MOUSEMOVE' and self.drawing:
            self.current_x, self.current_y = event.mouse_region_x, event.mouse_region_y
            return {'RUNNING_MODAL'}
        elif event.type == 'LEFTMOUSE' and event.value == 'RELEASE' and self.drawing:
            self.current_x, self.current_y = event.mouse_region_x, event.mouse_region_y
            self.drawing = False
            bbox = self.calculate_bbox(context)
            if bbox:
                context.scene.hasar_bbox_preview = bbox
                if self._handle:
                    bpy.types.SpaceImageEditor.draw_handler_remove(self._handle, 'WINDOW')
                    self._handle = None
                bpy.ops.hasar.bbox_ozellikleri('INVOKE_DEFAULT')
                return {'FINISHED'}
            return {'RUNNING_MODAL'}
        elif event.type in {'RIGHTMOUSE', 'ESC'}:
            if self._handle: bpy.types.SpaceImageEditor.draw_handler_remove(self._handle, 'WINDOW')
            context.scene.hasar_interaktif_mod = False
            return {'CANCELLED'}
        return {'PASS_THROUGH'}
    def calculate_bbox(self, context):
        try:
            space = context.space_data
            img_width, img_height = space.image.size
            start_uv = context.region.view2d.region_to_view(self.start_x, self.start_y)
            end_uv = context.region.view2d.region_to_view(self.current_x, self.current_y)
            start_x, start_y = int(start_uv[0] * img_width), int((1.0 - start_uv[1]) * img_height)
            end_x, end_y = int(end_uv[0] * img_width), int((1.0 - end_uv[1]) * img_height)
            x, y = min(start_x, end_x), min(start_y, end_y)
            width, height = abs(end_x - start_x), abs(end_y - start_y)
            return (max(0, min(x, img_width - 1)), max(0, min(y, img_height - 1)), max(10, min(width, img_width - x)), max(10, min(height, img_height - y)))
        except: return None
    def draw_callback(self, op, context):
        if not self.drawing: return
        x1, y1 = min(self.start_x, self.current_x), min(self.start_y, self.current_y)
        x2, y2 = max(self.start_x, self.current_x), max(self.start_y, self.current_y)
        shader = gpu.shader.from_builtin('UNIFORM_COLOR')
        gpu.state.blend_set('ALPHA')
        gpu.state.line_width_set(3.0)
        vertices = ((x1, y1), (x2, y1), (x2, y1), (x2, y2), (x2, y2), (x1, y2), (x1, y2), (x1, y1))
        batch = batch_for_shader(shader, 'LINES', {"pos": vertices})
        shader.bind()
        shader.uniform_float("color", (1.0, 0.0, 0.0, 1.0))
        batch.draw(shader)
        gpu.state.blend_set('NONE')
        gpu.state.line_width_set(1.0)

class HASAR_OT_poligon_manuel_ekle(bpy.types.Operator):
    bl_idname = "hasar.poligon_manuel_ekle"
    bl_label = "Draw Polygon"
    points = []
    _handle = None
    current_x: IntProperty(default=0)
    current_y: IntProperty(default=0)
    @classmethod
    def poll(cls, context): return context.area.type == 'IMAGE_EDITOR' and context.space_data.image
    def invoke(self, context, event):
        self.points = []
        context.window_manager.modal_handler_add(self)
        args = (self, context)
        self._handle = bpy.types.SpaceImageEditor.draw_handler_add(self.draw_callback, args, 'WINDOW', 'POST_PIXEL')
        context.scene.hasar_interaktif_mod = True
        context.scene.hasar_sekil_tipi = 'polygon'
        return {'RUNNING_MODAL'}
    def modal(self, context, event):
        context.area.tag_redraw()
        if event.type == 'LEFTMOUSE' and event.value == 'PRESS':
            self.points.append((event.mouse_region_x, event.mouse_region_y))
            return {'RUNNING_MODAL'}
        elif event.type == 'MOUSEMOVE':
            self.current_x, self.current_y = event.mouse_region_x, event.mouse_region_y
            return {'RUNNING_MODAL'}
        elif event.type == 'RIGHTMOUSE' and event.value == 'PRESS' and len(self.points) >= 3:
            image_coords = []
            for px, py in self.points:
                uv = context.region.view2d.region_to_view(px, py)
                x = int(uv[0] * context.space_data.image.size[0])
                y = int((1.0 - uv[1]) * context.space_data.image.size[1])
                image_coords.append({"x": max(0, x), "y": max(0, y)})

            context.scene.hasar_poligon_points = json.dumps(image_coords)
            xs, ys = [p['x'] for p in image_coords], [p['y'] for p in image_coords]
            context.scene.hasar_bbox_preview = (min(xs), min(ys), max(xs)-min(xs), max(ys)-min(ys))
            if self._handle: bpy.types.SpaceImageEditor.draw_handler_remove(self._handle, 'WINDOW')
            bpy.ops.hasar.bbox_ozellikleri('INVOKE_DEFAULT')
            return {'FINISHED'}
        elif event.type == 'ESC':
            if self._handle: bpy.types.SpaceImageEditor.draw_handler_remove(self._handle, 'WINDOW')
            context.scene.hasar_interaktif_mod = False
            return {'CANCELLED'}
        return {'PASS_THROUGH'}
    def draw_callback(self, op, context):
        if len(self.points) == 0: return
        shader = gpu.shader.from_builtin('UNIFORM_COLOR')
        gpu.state.blend_set('ALPHA')
        gpu.state.line_width_set(3.0)
        if len(self.points) > 1:
            verts = []
            for i in range(len(self.points) - 1):
                verts.append(self.points[i]); verts.append(self.points[i+1])
            batch = batch_for_shader(shader, 'LINES', {"pos": verts})
            shader.bind()
            shader.uniform_float("color", (0.0, 1.0, 0.0, 1.0))
            batch.draw(shader)
        if len(self.points) > 0:
            batch = batch_for_shader(shader, 'LINES', {"pos": [self.points[-1], (self.current_x, self.current_y)]})
            shader.uniform_float("color", (0.5, 0.5, 0.5, 0.5))
            batch.draw(shader)
        gpu.state.blend_set('NONE')

class HASAR_OT_bbox_ozellikleri(bpy.types.Operator):
    bl_idname = "hasar.bbox_ozellikleri"
    bl_label = "Damage Properties"
    tip: EnumProperty(name="Type", items=_tip_enum_items)
    guven: FloatProperty(name="Confidence (%)", default=80.0, min=0.0, max=100.0)
    ozel_notlar: StringProperty(name="Notes", default="")
    def invoke(self, context, event):
        try:
            self.tip = 'catlak'
        except Exception:
            pass
        return context.window_manager.invoke_props_dialog(self, width=400)
    def draw(self, context):
        layout = self.layout
        layout.prop(self, "tip", text=t('rap_type', context))
        layout.prop(self, "guven", text=_m("Güven (%)", "Confidence (%)", context), slider=True)
        layout.prop(self, "ozel_notlar", text=_m("Notlar", "Notes", context))
    def execute(self, context):
        bbox = context.scene.hasar_bbox_preview
        cephe = context.scene.hasar_raporu_props.cepheler[context.scene.hasar_raporu_props.active_cephe_index]
        hasar = cephe.hasarlar.add()
        hasar.tip = self.tip
        _palet_tip_ekle(context.scene, hasar.tip, ozel=True)
        hasar.x, hasar.y, hasar.genislik, hasar.yukseklik = bbox[0], bbox[1], bbox[2], bbox[3]
        hasar.guven = self.guven
        hasar.ozel_notlar = self.ozel_notlar
        hasar.manuel_eklendi = True
        if context.scene.hasar_sekil_tipi == 'polygon' and context.scene.hasar_poligon_points:
            hasar.sekil_tipi = 'polygon'
            hasar.poligon_noktalari = context.scene.hasar_poligon_points
        else: hasar.sekil_tipi = 'box'
        context.scene.hasar_bbox_preview = (0, 0, 0, 0)
        context.scene.hasar_interaktif_mod = False
        context.scene.hasar_poligon_points = ""
        trigger_preview_update(self, context)
        return {'FINISHED'}

class HASAR_OT_bbox_onayla(bpy.types.Operator):
    bl_idname = "hasar.bbox_onayla"
    bl_label = "Confirm"
    def execute(self, context):
        bpy.ops.hasar.bbox_ozellikleri('INVOKE_DEFAULT')
        return {'FINISHED'}

class HASAR_OT_bbox_iptal(bpy.types.Operator):
    bl_idname = "hasar.bbox_iptal"
    bl_label = "Cancel"
    def execute(self, context):
        context.scene.hasar_bbox_preview = (0, 0, 0, 0)
        context.scene.hasar_interaktif_mod = False
        return {'FINISHED'}

class HASAR_OT_manuel_json_kaydet(bpy.types.Operator):
    bl_idname = "hasar.manuel_json_kaydet"
    bl_label = "Save Manual Damages as JSON"
    filepath: StringProperty(subtype="FILE_PATH", default="manuel_hasarlar.json")
    def execute(self, context):
        props = context.scene.hasar_raporu_props
        manuel_hasarlar = []
        for cephe in props.cepheler:
            for hasar in cephe.hasarlar:
                if hasar.manuel_eklendi or hasar.duzenlendi:
                    manuel_hasarlar.append({
                        'cephe': cephe.name, 'tip': hasar.tip, 'x': hasar.x, 'y': hasar.y,
                        'genislik': hasar.genislik, 'yukseklik': hasar.yukseklik, 'guven': hasar.guven,
                        'sekil_tipi': hasar.sekil_tipi, 'poligon_noktalari': hasar.poligon_noktalari
                    })
        with open(self.filepath, 'w', encoding='utf-8') as f: json.dump(manuel_hasarlar, f, ensure_ascii=False, indent=4)
        return {'FINISHED'}
    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}


def _cephe_hasar_json(cephe):
    """Bir cephenin GÜNCEL hasar listesi (manuel eklenenler dahil, silinenler hariç)."""
    liste = []
    for h in cephe.hasarlar:
        pts = h.poligon_noktalari
        try:
            pts = json.loads(pts) if pts else []
        except Exception:
            pts = []
        liste.append({
            'tip': h.tip, 'alt_sinif': h.alt_sinif,
            'x': h.x, 'y': h.y, 'genislik': h.genislik, 'yukseklik': h.yukseklik,
            'guven': round(float(h.guven), 2), 'ozel_notlar': h.ozel_notlar,
            'sekil_tipi': h.sekil_tipi, 'poligon_noktalari': pts,
            'manuel_eklendi': bool(h.manuel_eklendi), 'duzenlendi': bool(h.duzenlendi),
        })
    return {
        'cephe': cephe.name,
        'gorsel': os.path.basename(cephe.image_path_raw or cephe.image_path or ""),
        'tespit_sayisi': len(liste),
        'tespitler': liste,
    }


def _guvenli_dosya_adi(ad):
    ad = re.sub(r'[\\/:*?"<>|]+', '_', str(ad)).strip(' .') or 'cephe'
    return ad


class HASAR_OT_cephe_json_indir(bpy.types.Operator):
    bl_idname = "hasar.cephe_json_indir"
    bl_label = "Download Facade JSON"

    filepath: StringProperty(subtype="FILE_PATH")
    directory: StringProperty(subtype="DIR_PATH")
    filter_glob: StringProperty(default="*.json", options={'HIDDEN'})
    cephe_index: IntProperty(default=0)
    tum: BoolProperty(default=False, options={'HIDDEN'})

    def invoke(self, context, event):
        props = context.scene.hasar_raporu_props
        if not self.tum:
            if not (0 <= self.cephe_index < len(props.cepheler)):
                self.report({'WARNING'}, _m("Geçersiz cephe indeksi.", "Invalid facade index."))
                return {'CANCELLED'}
            self.filepath = _guvenli_dosya_adi(props.cepheler[self.cephe_index].name) + "_hasarlar.json"
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        props = context.scene.hasar_raporu_props
        try:
            if self.tum:
                klasor = bpy.path.abspath(self.directory)
                os.makedirs(klasor, exist_ok=True)
                kullanilan = set()
                n = 0
                for i, c in enumerate(props.cepheler):
                    ad = _guvenli_dosya_adi(c.name)
                    if ad in kullanilan:
                        ad = f"{ad}_{i + 1}"
                    kullanilan.add(ad)
                    with open(os.path.join(klasor, ad + "_hasarlar.json"), 'w', encoding='utf-8') as f:
                        json.dump(_cephe_hasar_json(c), f, ensure_ascii=False, indent=2)
                    n += 1
                self.report({'INFO'}, _m(f"{n} cephe için JSON kaydedildi → {klasor}",
                                         f"JSON saved for {n} facade(s) → {klasor}"))
            else:
                if not (0 <= self.cephe_index < len(props.cepheler)):
                    return {'CANCELLED'}
                yol = bpy.path.abspath(self.filepath)
                if not yol.lower().endswith('.json'):
                    yol += '.json'
                with open(yol, 'w', encoding='utf-8') as f:
                    json.dump(_cephe_hasar_json(props.cepheler[self.cephe_index]), f, ensure_ascii=False, indent=2)
                self.report({'INFO'}, _m(f"JSON kaydedildi → {yol}", f"JSON saved → {yol}"))
        except Exception as e:
            self.report({'ERROR'}, _m(f"JSON kaydedilemedi: {e}", f"Could not save JSON: {e}"))
            return {'CANCELLED'}
        return {'FINISHED'}


class HASAR_PT_panel(bpy.types.Panel):
    bl_label = ""
    bl_idname = "HASAR_PT_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Damage Detect"
    bl_order = 3

    @classmethod
    def poll(cls, context):
        return context.scene.dd_active_module == 'RAPOR'

    def draw_header(self, context):
        self.layout.label(text=t('mod_rapor', context))

    def draw(self, context):
        layout = self.layout
        props = context.scene.hasar_raporu_props
        renk_props = context.scene.hasar_renkleri

        box = layout.box()
        box.label(text=t('rap_project', context), icon='INFO')
        box.prop(props, "proje_adi", text=t('rap_proj_name', context))
        box.prop(props, "proje_adresi", text=t('rap_proj_addr', context))

        box.separator()
        box.label(text=t('rap_building', context), icon='TEXT')
        box.label(text=t('rap_multiline_info', context), icon='INFO')

        row = box.row()
        row.prop(props, "bina_bilgileri", text="")

        row = box.row(align=True)
        op = row.operator("hasar.text_paste_simple", text=t('rap_paste', context), icon='PASTEDOWN')
        op.target = 'bina'
        op = row.operator("hasar.text_clear_simple", text=t('rap_clear', context), icon='TRASH')
        op.target = 'bina'

        box.prop(props, "rapor_tarihi", text=t('rap_date', context))
        box.prop(props, "hazirlayan", text=t('rap_author', context))

        box = layout.box()
        box.label(text=t('rap_facades', context), icon='MOD_BUILD')
        box.prop(props, "cephe_sayisi", text=t('rap_facade_count', context))

        row = box.row()
        col_liste = row.column()
        col_liste.template_list("HASAR_UL_cephe_list", "",
                                props, "cepheler",
                                props, "active_cephe_index", rows=4)

        col_btn = row.column(align=True)
        col_btn.scale_y = 1.0
        op_up = col_btn.operator("hasar.cephe_tasi", text="", icon='TRIA_UP')
        op_up.direction = 'UP'
        op_dn = col_btn.operator("hasar.cephe_tasi", text="", icon='TRIA_DOWN')
        op_dn.direction = 'DOWN'
        col_btn.separator()
        op_sil = col_btn.operator("hasar.cephe_sil", text="", icon='TRASH')
        op_sil.cephe_index = props.active_cephe_index

        if props.cepheler and 0 <= props.active_cephe_index < len(props.cepheler):
            cephe = props.cepheler[props.active_cephe_index]
            col = box.column(align=True)
            col.prop(cephe, "name", text=t('rap_facade_name', context))

            row = col.row(align=True); row.label(text=t('rap_raw_img', context))
            row = col.row(align=True); row.prop(cephe, "image_path_raw", text=""); op = row.operator("hasar.cephe_goruntu_raw_yukle", text="", icon='FILE_FOLDER'); op.cephe_index = props.active_cephe_index
            row = col.row(align=True); row.label(text=t('rap_label_img', context))
            row = col.row(align=True); row.prop(cephe, "image_path", text=""); op = row.operator("hasar.cephe_goruntu_yukle", text="", icon='FILE_FOLDER'); op.cephe_index = props.active_cephe_index
            row = col.row(align=True); row.label(text=t('rap_yolo_json', context))
            row = col.row(align=True); row.prop(cephe, "hasar_json_path", text=""); op = row.operator("hasar.yolo_json_yukle", text="", icon='FILE_FOLDER'); op.cephe_index = props.active_cephe_index
            row = col.row(align=True); row.label(text=t('rap_depth_map', context))
            row = col.row(align=True); row.prop(cephe, "depth_map_path", text=""); op = row.operator("hasar.depth_map_yukle", text="", icon='FILE_FOLDER'); op.cephe_index = props.active_cephe_index

            layout.separator()
            sinir_box = box.box()
            sinir_pts = parse_sinir_noktalari(cephe.bina_siniri_noktalari)
            sinir_var = sinir_pts is not None

            if sinir_var:
                sinir_box.label(text=f"✓ {t('rap_boundary_defined', context)}: {len(sinir_pts)} {t('rap_boundary_pts', context)}", icon='CHECKMARK')
            else:
                sinir_box.label(text=t('rap_boundary_none', context), icon='VIEW_ORTHO')

            row = sinir_box.row(align=True)
            row.scale_y = 1.3
            op = row.operator("hasar.bina_siniri_ciz", text=t('rap_draw_boundary', context), icon='GREASEPENCIL')
            op.cephe_index = props.active_cephe_index

            if sinir_var:
                op2 = row.operator("hasar.bina_siniri_temizle", text=t('rap_clear', context), icon='TRASH')
                op2.cephe_index = props.active_cephe_index

                row2 = sinir_box.row(align=True)
                op3 = row2.operator("hasar.sinir_disi_temizle",
                                    text=t('rap_apply_boundary', context), icon='MOD_MASK')
                op3.cephe_index = props.active_cephe_index
                op4 = row2.operator("hasar.siniri_goster",
                                    text=t('rap_show_boundary', context), icon='HIDE_OFF')
                op4.cephe_index = props.active_cephe_index

                sinir_box.label(text=t('rap_boundary_warn', context), icon='INFO')

            layout.separator()
            sub_box_not = box.box()
            sub_box_not.label(text=t('rap_author_note', context), icon='TEXT')
            sub_box_not.label(text=t('rap_multiline_info', context), icon='INFO')
            sub_box_not.prop(cephe, "cephe_notu", text="")
            row = sub_box_not.row(align=True)
            op = row.operator("hasar.text_paste_simple", text=t('rap_paste', context), icon='PASTEDOWN')
            op.target = 'not'
            op.cephe_idx = props.active_cephe_index
            op = row.operator("hasar.text_clear_simple", text=t('rap_clear', context), icon='TRASH')
            op.target = 'not'
            op.cephe_idx = props.active_cephe_index

            if len(cephe.hasarlar) > 0 and (cephe.image_path_raw or cephe.image_path):
                layout.separator()
                preview_box = layout.box()
                col = preview_box.column(align=True)
                col.label(text=t('rap_view_modes', context), icon='IMAGE_DATA')
                row = col.row(align=True)
                row.scale_y = 1.3
                op = row.operator("hasar.canli_onizleme", text=t('rap_preview_heat', context), icon='FORCE_TURBULENCE'); op.mod = 'HEATMAP'
                op = row.operator("hasar.canli_onizleme", text=t('rap_preview_depth', context), icon='MOD_OCEAN'); op.mod = 'DEPTHMAP'
                row = col.row(align=True)
                row.scale_y = 1.3
                op = row.operator("hasar.canli_onizleme", text=t('rap_preview_stylized', context), icon='BRUSH_DATA'); op.mod = 'STYLIZED'
                op = row.operator("hasar.canli_onizleme", text=t('rap_preview_orig', context), icon='FILE_IMAGE'); op.mod = 'ORIGINAL'

            sub_box = box.box()
            header = sub_box.row(align=True)
            header.label(text=f"{t('rap_damages', context)} ({len(cephe.hasarlar)})", icon='ERROR')
            header.operator("hasar.manuel_json_kaydet", text="", icon='FILE')
            header.operator("hasar.hasar_deselect", text="", icon='X')

            sub_box.template_list(
                "HASAR_UL_hasar_list", "inline",
                cephe, "hasarlar",
                props, "active_hasar_index",
                rows=8,
            )

            jrow = sub_box.row(align=True)
            op_j = jrow.operator("hasar.cephe_json_indir", text=t('rap_json_this', context), icon='EXPORT')
            op_j.cephe_index = props.active_cephe_index
            op_j.tum = False
            op_ja = jrow.operator("hasar.cephe_json_indir", text=t('rap_json_all', context), icon='EXPORT')
            op_ja.tum = True

            if 0 <= props.active_hasar_index < len(cephe.hasarlar):
                hasar = cephe.hasarlar[props.active_hasar_index]
                detail_col = sub_box.column(align=True)
                detail_col.scale_y = 0.9

                tip_row = detail_col.row(align=True)
                tip_row.label(text=t('rap_type', context), icon='MODIFIER')
                tip_row.prop(hasar, "tip_enum", text="")
                op_tip = tip_row.operator("hasar.tip_degistir", text=t('rap_apply', context), icon='CHECKMARK')
                op_tip.cephe_index = props.active_cephe_index
                op_tip.hasar_index = props.active_hasar_index

                detail_col.label(text=f"→ {hasar_display(hasar.tip, context)}", icon='INFO')

                alt_row = detail_col.row(align=True)
                alt_row.label(text=t('rap_subtype', context), icon='OUTLINER_OB_GROUP_INSTANCE')
                alt_row.prop(hasar, "alt_sinif", text="")

                if hasar.ozel_notlar:
                    detail_col.label(text=f"{t('rap_note_label', context)} {hasar.ozel_notlar}", icon='TEXT')

                info_row = detail_col.row(align=True)
                shape_disp = t('rap_info_polygon', context) if hasar.sekil_tipi == 'polygon' else t('rap_info_box', context)
                info_row.label(text=f"{t('rap_info_conf', context)}: %{hasar.guven:.0f}  |  "
                                    f"{shape_disp}  |  "
                                    f"{hasar.genislik}×{hasar.yukseklik}px",
                               icon='INFO')


        layout.separator()
        renk_box = layout.box()
        renk_box.label(text=t('rap_color_palette', context), icon='COLOR')
        renk_box.label(text=t('pal_info', context), icon='INFO')
        if len(renk_props.liste) == 0:
            renk_box.operator("hasar.palet_esitle", text=t('pal_create', context), icon='FILE_REFRESH')
        else:
            renk_box.template_list("HASAR_UL_palet", "", renk_props, "liste", renk_props, "liste_index",
                                   rows=min(max(len(renk_props.liste), 3), 9))
            if 0 <= renk_props.liste_index < len(renk_props.liste):
                pit = renk_props.liste[renk_props.liste_index]
                pcol = renk_box.column(align=True)
                pcol.prop(pit, "ad", text=t('pal_name', context))
                pcol.label(text=f"{t('pal_key', context)}: {pit.tip}")
        prow = renk_box.row(align=True)
        prow.operator("hasar.palet_esitle", text=t('pal_sync', context), icon='FILE_REFRESH')
        prow.operator("hasar.palet_ekle", text=t('pal_add', context), icon='ADD')
        prow.operator("hasar.palet_sil", text="", icon='REMOVE')
        renk_box.operator("hasar.renkleri_sifirla", text=t('rap_default_colors', context), icon='LOOP_BACK')

        layout.separator()
        box = layout.box()
        box.label(text=t('rap_map_modes', context), icon='IMAGE_DATA')
        row = box.row()
        row.prop(props, "show_heatmap", text=t('rap_facade_heatmap', context), toggle=True)
        row.prop(props, "show_depthmap", text=t('rap_facade_depth', context), toggle=True)
        if props.show_heatmap or props.show_depthmap:
            box.prop(props, "heatmap_opacity", text=t('rap_heatmap_opacity', context), slider=True)
            box.prop(props, "show_heatmap_labels", text=t('rap_show_heat_labels', context), toggle=True)
            box.prop(props, "show_depthmap_damages", text=t('rap_show_depth_dmg', context), toggle=True)

        box.prop(props, "show_adet_raporda", text=t('rap_adet_show', context), toggle=True)
        if props.show_adet_raporda:
            col = box.column(align=True)
            col.label(text=t('rap_adet_types', context))
            row = col.row()
            row.prop(props, "adet_goster_bitki", text=t('dt_bitki', context))
            row.prop(props, "adet_goster_catlak", text=t('dt_catlak', context))
            row = col.row()
            row.prop(props, "adet_goster_ciceklenme", text=t('dt_ciceklenme', context))
            row.prop(props, "adet_goster_leke", text=t('dt_leke', context))
            row = col.row()
            row.prop(props, "adet_goster_leke_beyaz", text=t('dt_leke_beyaz', context))
            row.prop(props, "adet_goster_malzemekaybi", text=t('dt_malzemekaybi', context))
            row = col.row()
            row.prop(props, "adet_goster_yosun", text=t('dt_yosun', context))

        layout.separator()
        gbox = layout.box()
        gbox.label(text=t('rap_view_modes', context), icon='BRUSH_DATA')
        row = gbox.row()
        row.prop(props, "show_stylized", text=t('rap_facade_stylized', context), toggle=True)
        if props.show_stylized:
            gbox.prop(props, "stylized_opacity", text=t('rap_stylized_opacity', context), slider=True)
            gbox.prop(props, "stylized_detay", text=t('rap_stylized_detail', context), slider=True)
            gbox.prop(props, "stylized_cizgi", text=t('rap_stylized_line', context), slider=True)
            gbox.prop(props, "stylized_gurultu", text=t('rap_stylized_noise', context), slider=True)
            gbox.prop(props, "stylized_hasar_kontur", text=t('rap_stylized_outline', context), slider=True)

        secili_mod_sayisi = sum([props.show_heatmap, props.show_depthmap, props.show_stylized])

        layout.separator()
        layout.prop(props, "rapor_sablonu", text=t('rap_template', context))
        layout.label(text=t('rap_html_note', context), icon='INFO')

        layout.separator()
        row = layout.row()
        row.scale_y = 1.5
        op = row.operator("hasar.rapor_olustur", text=t('rap_create_html', context), icon='FILE_TEXT')
        if secili_mod_sayisi == 0:
            row.enabled = False
            layout.label(text=t('rap_select_one_mode', context), icon='ERROR')


class HASAR_PT_image_editor_panel(bpy.types.Panel):
    bl_label = ""
    bl_idname = "HASAR_PT_image_editor_panel"
    bl_space_type = 'IMAGE_EDITOR'
    bl_region_type = 'UI'
    bl_category = "Damage Detect"

    def draw_header(self, context):
        self.layout.label(text=t('lbl_hasar_algi', context))

    def draw(self, context):
        layout = self.layout
        props = context.scene.hasar_raporu_props
        if props.active_cephe_index < len(props.cepheler):
            cephe = props.cepheler[props.active_cephe_index]
            if cephe.image_path_raw or cephe.image_path:
                box = layout.box()
                box.label(text=t('rap_manual_add', context), icon='GREASEPENCIL')

                row = box.row(align=True)
                row.operator("hasar.ekrandan_sec", text=t('rap_select_from_img', context), icon='RESTRICT_SELECT_OFF')

                row = box.row(align=True)
                row.operator("hasar.interaktif_manuel_ekle", text=t('rap_draw_box', context), icon='CUBE')
                row.operator("hasar.poligon_manuel_ekle", text=t('rap_draw_poly', context), icon='MESH_DATA')

                sinir_box2 = box.box()
                sinir_box2.label(text=t('rap_boundary_box', context), icon='VIEW_ORTHO')
                sinir_pts2 = parse_sinir_noktalari(cephe.bina_siniri_noktalari)
                if sinir_pts2:
                    sinir_box2.label(text=f"✓ {len(sinir_pts2)} {t('rap_boundary_ok', context)}", icon='CHECKMARK')
                row_s = sinir_box2.row(align=True)
                op_s = row_s.operator("hasar.bina_siniri_ciz", text=t('rap_draw_boundary', context), icon='GREASEPENCIL')
                op_s.cephe_index = props.active_cephe_index
                if sinir_pts2:
                    op_sc = row_s.operator("hasar.bina_siniri_temizle", text="", icon='TRASH')
                    op_sc.cephe_index = props.active_cephe_index
                    op_ap = sinir_box2.operator("hasar.sinir_disi_temizle",
                                                text=t('rap_apply_boundary', context), icon='MOD_MASK')
                    op_ap.cephe_index = props.active_cephe_index

                if context.scene.hasar_interaktif_mod:
                    info_box = box.box()
                    if context.scene.hasar_sekil_tipi == 'polygon':
                        info_box.label(text=t('rap_polygon_mode', context), icon='MESH_DATA')
                    else:
                        info_box.label(text=t('rap_select_mode', context), icon='CUBE')

                    row = info_box.row()
                    row.operator("hasar.bbox_onayla", text=t('rap_confirm', context), icon='CHECKMARK')
                    row.operator("hasar.bbox_iptal", text=t('rap_cancel', context), icon='X')

                if (0 <= props.active_hasar_index < len(cephe.hasarlar)):
                    hasar2 = cephe.hasarlar[props.active_hasar_index]
                    edit_row = box.row()
                    op_ed = edit_row.operator("hasar.poligon_duzenle",
                                              text=f"{t('rap_edit_polygon', context)}: {hasar_display(hasar2.tip, context)}",
                                              icon='EDITMODE_HLT')
                    op_ed.cephe_index = props.active_cephe_index
                    op_ed.hasar_index = props.active_hasar_index
            else:
                layout.label(text=t('rap_no_image', context))


# =====================================================================
#  GUIDE — persistent tab
# =====================================================================

class DD_OT_show_quick_guide(bpy.types.Operator):
    bl_idname = "dd.show_quick_guide"
    bl_label = "Quick Guide"

    def execute(self, context):
        return {'FINISHED'}

    def invoke(self, context, event):
        return context.window_manager.invoke_popup(self, width=380)

    def draw(self, context):
        layout = self.layout
        col = layout.column(align=True)
        col.label(text=t('qg_1', context), icon='OBJECT_DATA')
        col.label(text=t('qg_2', context), icon='CAMERA_DATA')
        col.label(text=t('qg_3', context), icon='VIEWZOOM')
        col.label(text=t('qg_4', context), icon='FILE_TEXT')
        layout.separator(factor=0.4)
        layout.label(text=t('qg_more', context), icon='INFO')


class DD_OT_set_module(bpy.types.Operator):
    """Modül sekmesi — açıklaması dile göre dinamik üretilir."""
    bl_idname = "dd.set_module"
    bl_label = "Module"
    bl_options = {'INTERNAL'}

    module: StringProperty(default='ORTOFOTO')

    def execute(self, context):
        context.scene.dd_active_module = self.module
        return {'FINISHED'}


class DD_PT_guide(bpy.types.Panel):
    bl_label = ""
    bl_idname = "DD_PT_guide"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Damage Detect"
    bl_order = 5

    @classmethod
    def poll(cls, context):
        return context.scene.dd_active_module == 'REHBER' and context.scene.dd_show_guide_tab

    def draw_header(self, context):
        self.layout.label(text=t('mod_rehber', context))

    def draw(self, context):
        layout = self.layout
        layout.label(text=t('guide_title', context), icon='HELP')
        layout.label(text=t('guide_hint1', context), icon='INFO')
        layout.label(text=t('guide_hint2', context))
        layout.operator("dd.show_quick_guide", text=t('guide_quick', context), icon='WINDOW')
        layout.separator(factor=0.4)
        layout.label(text=t('guide_flow', context), icon='TRIA_DOWN')


class DD_PT_guide_ortofoto(bpy.types.Panel):
    bl_label = ""
    bl_idname = "DD_PT_guide_ortofoto"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Damage Detect"
    bl_parent_id = "DD_PT_guide"
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        return context.scene.dd_active_module == 'REHBER' and context.scene.dd_show_guide_tab

    def draw_header(self, context):
        self.layout.label(text=t('g_orto_title', context))

    def draw(self, context):
        _draw_guide_lines(self.layout, 'ortofoto', context)


class DD_PT_guide_yolo(bpy.types.Panel):
    bl_label = ""
    bl_idname = "DD_PT_guide_yolo"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Damage Detect"
    bl_parent_id = "DD_PT_guide"
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        return context.scene.dd_active_module == 'REHBER' and context.scene.dd_show_guide_tab

    def draw_header(self, context):
        self.layout.label(text=t('g_yolo_title', context))

    def draw(self, context):
        _draw_guide_lines(self.layout, 'yolo', context)


class DD_PT_guide_rapor(bpy.types.Panel):
    bl_label = ""
    bl_idname = "DD_PT_guide_rapor"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Damage Detect"
    bl_parent_id = "DD_PT_guide"
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        return context.scene.dd_active_module == 'REHBER' and context.scene.dd_show_guide_tab

    def draw_header(self, context):
        self.layout.label(text=t('g_rapor_title', context))

    def draw(self, context):
        _draw_guide_lines(self.layout, 'rapor', context)


class HASAR_OT_cephe_tasi(bpy.types.Operator):
    bl_idname = "hasar.cephe_tasi"
    bl_label = "Move Facade"

    direction: EnumProperty(items=[('UP', "Up", ""), ('DOWN', "Down", "")], default='UP')

    def execute(self, context):
        props = context.scene.hasar_raporu_props
        idx = props.active_cephe_index
        n = len(props.cepheler)
        if not (0 <= idx < n):
            return {'CANCELLED'}
        yeni = idx - 1 if self.direction == 'UP' else idx + 1
        if not (0 <= yeni < n):
            return {'CANCELLED'}          # zaten en üstte / en altta
        props.cepheler.move(idx, yeni)
        props.active_cephe_index = yeni   # seçim, taşınan cepheyi takip etsin
        props.active_hasar_index = -1
        for area in context.screen.areas:
            area.tag_redraw()
        return {'FINISHED'}


class HASAR_OT_cephe_sil(bpy.types.Operator):
    bl_idname = "hasar.cephe_sil"
    bl_label = "Delete Facade"

    cephe_index: IntProperty()

    def invoke(self, context, event):
        props = context.scene.hasar_raporu_props
        if not (0 <= self.cephe_index < len(props.cepheler)):
            self.report({'WARNING'}, _m("Geçersiz cephe indeksi.", "Invalid facade index."))
            return {'CANCELLED'}
        try:
            return context.window_manager.invoke_confirm(
                self, event,
                title=_m("Cephe silinsin mi?", "Delete facade?", context),
                message=_m("Seçili cephe ve hasar listesi silinecek.", "The selected facade and its damage list will be deleted.", context),
                confirm_text=_m("Sil", "Delete", context))
        except TypeError:
            return context.window_manager.invoke_confirm(self, event)

    def execute(self, context):
        props = context.scene.hasar_raporu_props
        if not (0 <= self.cephe_index < len(props.cepheler)):
            self.report({'WARNING'}, _m("Geçersiz cephe indeksi.", "Invalid facade index."))
            return {'CANCELLED'}

        cephe_adi = props.cepheler[self.cephe_index].name

        props.cepheler.remove(self.cephe_index)

        yeni_len = len(props.cepheler)
        if yeni_len == 0:
            props.active_cephe_index = 0
        elif props.active_cephe_index >= yeni_len:
            props.active_cephe_index = yeni_len - 1

        props.cephe_sayisi = yeni_len

        self.report({'INFO'}, _m(f"'{cephe_adi}' cephesi silindi. Kalan: {yeni_len}", f"'{cephe_adi}' facade deleted. Remaining: {yeni_len}"))
        return {'FINISHED'}


# =====================================================================
#  CENTRAL PANEL (HUB) — module selector + language + register/unregister
# =====================================================================

class DD_PT_hub(bpy.types.Panel):
    bl_label = "Damage Detect"
    bl_idname = "DD_PT_hub"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Damage Detect"
    bl_order = 0

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        # ── LANGUAGE SELECTOR (top) ──
        lang_box = layout.box()
        lang_box.label(text=t('hub_language', context), icon='WORLD')
        row = lang_box.row(align=True)
        row.scale_y = 1.3
        row.prop_enum(scene, "dd_dil", 'TR')
        row.prop_enum(scene, "dd_dil", 'EN')

        # ── MODULE SWITCHES ──
        col = layout.column(align=True)
        col.scale_y = 1.6
        _tabs = [('ORTOFOTO', 'mod_ortofoto', 'CAMERA_DATA'),
                 ('YOLO', 'mod_yolo', 'VIEWZOOM'),
                 ('RAPOR', 'mod_rapor', 'FILE_TEXT')]
        if scene.dd_show_guide_tab:
            _tabs.append(('REHBER', 'mod_rehber', 'HELP'))
        for _mod, _key, _icon in _tabs:
            op = col.operator("dd.set_module", text=t(_key, context), icon=_icon,
                              depress=(scene.dd_active_module == _mod))
            op.module = _mod

        layout.prop(scene, "dd_show_guide_tab", text=t('hub_show_guide', context), icon='HELP')


ortofoto_classes = (
    OctagonRenderProperties,
    RENDER_OT_add_preview_camera,
    RENDER_OT_switch_to_camera,
    RENDER_OT_next_angle,
    RENDER_OT_previous_angle,
    RENDER_OT_execute_master_render,
    VIEW3D_PT_octagon_render_panel,
)

yolo_classes = (
    HASAR_ImageItem,
    SinifEsikItem,
    HasarTespitProperties,
    HASAR_UL_ImageList,
    HASAR_UL_sinif_esik_list,
    HASAR_OT_install_ultralytics,
    HASAR_OT_load_model,
    HASAR_OT_browse_model,
    HASAR_OT_add_images,
    HASAR_OT_clear_images,
    HASAR_OT_remove_image,
    HASAR_OT_browse_output,
    HASAR_OT_run_detection,
    HASAR_PT_main_panel,
)

rapor_classes = (
    HasarRenkItem, HasarRenkleri, HasarItem, CepheItem, HasarRaporuProperties,
    HASAR_UL_cephe_list, HASAR_UL_hasar_list, HASAR_OT_tip_degistir,
    HASAR_OT_cephe_sil,
    HASAR_OT_cephe_tasi,
    HASAR_OT_cephe_goruntu_raw_yukle, HASAR_OT_cephe_goruntu_yukle,
    HASAR_OT_yolo_json_yukle, HASAR_OT_depth_map_yukle,
    HASAR_OT_hasar_sec, HASAR_OT_hasar_deselect, HASAR_OT_hasar_sil,
    HASAR_OT_text_paste_simple, HASAR_OT_text_clear_simple,
    HASAR_OT_manuel_json_kaydet, HASAR_OT_cephe_json_indir, HASAR_OT_renkleri_sifirla, HASAR_OT_rapor_olustur,
    HASAR_UL_palet, HASAR_OT_palet_esitle, HASAR_OT_palet_ekle, HASAR_OT_palet_sil,
    HASAR_PT_panel, HASAR_PT_image_editor_panel,
    HASAR_OT_interaktif_manuel_ekle,
    HASAR_OT_poligon_manuel_ekle, HASAR_OT_bbox_ozellikleri, HASAR_OT_bbox_onayla,
    HASAR_OT_bbox_iptal, HASAR_OT_canli_onizleme, HASAR_OT_poligon_duzenle,
    HASAR_OT_ekrandan_sec,
    HASAR_OT_bina_siniri_ciz,
    HASAR_OT_bina_siniri_temizle,
    HASAR_OT_sinir_disi_temizle,
    HASAR_OT_siniri_goster,
)

guide_classes = (
    DD_OT_show_quick_guide,
    DD_OT_set_module,
    DD_PT_guide,
    DD_PT_guide_ortofoto,
    DD_PT_guide_yolo,
    DD_PT_guide_rapor,
)

all_classes = (DD_PT_hub,) + ortofoto_classes + yolo_classes + rapor_classes + guide_classes


@bpy.app.handlers.persistent
def _dd_load_post(*args):
    try:
        bpy.app.timers.register(_palet_baslangic, first_interval=0.6)
    except Exception:
        pass


def register():
    _hatalar = []
    for cls in all_classes:
        try:
            _attach_op_description(cls)
            bpy.utils.register_class(cls)
        except Exception as _e:
            import traceback
            print(f"[DD] SINIF KAYDEDILEMEDI: {cls.__name__}: {_e}")
            traceback.print_exc()
            _hatalar.append(cls.__name__)
    if _hatalar:
        print("[DD] Kaydedilemeyen sınıflar:", _hatalar)

    # ── LANGUAGE PROPERTY ──
    bpy.types.Scene.dd_dil = EnumProperty(
        name="Interface Language",
        description="Switch interface language / Arayüz dilini değiştir",
        items=[
            ('TR', "Türkçe", "Türkçe arayüz"),
            ('EN', "English", "English interface"),
        ],
        default='TR',
        update=update_dd_dil,
    )

    bpy.types.Scene.dd_active_module = EnumProperty(
        name="Module",
        description="",
        items=[
            ('ORTOFOTO', "Ortofoto", "", 'CAMERA_DATA', 0),
            ('YOLO', "YOLO", "", 'VIEWZOOM', 1),
            ('RAPOR', "Rapor", "", 'FILE_TEXT', 2),
            ('REHBER', "Rehber", "", 'HELP', 3),
        ],
        default='ORTOFOTO',
    )

    bpy.types.Scene.dd_show_guide_tab = BoolProperty(
        name="Show Guide Tab",
        description="Rehber sekmesini göster/gizle  /  Show or hide the Guide tab",
        default=True,
    )

    bpy.types.Scene.octagon_render_props = PointerProperty(type=OctagonRenderProperties)
    bpy.types.Scene.hasar_props = PointerProperty(type=HasarTespitProperties)
    bpy.types.Scene.hasar_raporu_props = PointerProperty(type=HasarRaporuProperties)
    bpy.types.Scene.hasar_renkleri = PointerProperty(type=HasarRenkleri)
    bpy.types.Scene.hasar_interaktif_mod = BoolProperty(default=False)
    bpy.types.Scene.hasar_bbox_preview = IntVectorProperty(size=4, default=(0, 0, 0, 0))
    bpy.types.Scene.hasar_poligon_points = StringProperty(default="")
    bpy.types.Scene.hasar_sekil_tipi = StringProperty(default="box")

    # Palet: eklenti yüklenince ve dosya açılınca varsayılan + mevcut türleri listele
    try:
        if _dd_load_post not in bpy.app.handlers.load_post:
            bpy.app.handlers.load_post.append(_dd_load_post)
        bpy.app.timers.register(_palet_baslangic, first_interval=0.6)
    except Exception:
        pass


def unregister():
    try:
        if _dd_load_post in bpy.app.handlers.load_post:
            bpy.app.handlers.load_post.remove(_dd_load_post)
    except Exception:
        pass
    scene_props = [
        'dd_dil',
        'dd_active_module',
        'dd_show_guide_tab',
        'octagon_render_props',
        'hasar_props',
        'hasar_raporu_props', 'hasar_renkleri', 'hasar_interaktif_mod',
        'hasar_bbox_preview', 'hasar_poligon_points', 'hasar_sekil_tipi',
    ]
    for p in scene_props:
        if hasattr(bpy.types.Scene, p):
            delattr(bpy.types.Scene, p)

    for cls in reversed(all_classes):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()