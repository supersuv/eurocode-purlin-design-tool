"""
Purlin Design Tool - EN 1993-1-3:2006
"""
import streamlit as st
import plotly.graph_objects as go
from purlin_design.models import SectionType, SteelGrade, SagBarArrangement, TerrainCategory, RoofType, WindZone, SnowLoadZone, PurlinDesignInput as PDI
from purlin_design.sections import get_section_list, get_full_section_properties
from purlin_design.materials import get_steel_props, get_steel_grades_list
from purlin_design.loads import WIND_VELOCITY_MAP, SNOW_LOAD_MAP
from purlin_design.design import run_design_check, format_design_summary
from purlin_design.i18n import t, enum_translations

_LOCAL = {"en": {"res.gk":"Gk","res.qk":"Qk","res.sk":"Sk","res.wk":"Wk","res.mc_rd":"Mc,Rd","res.mb_rd":"Mb,Rd","res.vb_rd":"Vb,Rd"},"zh": {"res.gk":"恒载 Gk","res.qk":"活载 Qk","res.sk":"雪载 Sk","res.wk":"风载 Wk","res.mc_rd":"Mc,Rd（抗弯）","res.mb_rd":"Mb,Rd（LTB）","res.vb_rd":"Vb,Rd（抗剪）"}}
def _t(key, lang):
    return _LOCAL.get(lang, _LOCAL["en"]).get(key, t(key, lang))

st.set_page_config(page_title="Eurocode Purlin Design", layout="wide")
if "lang" not in st.session_state: st.session_state.lang = "en"
lang = st.session_state.lang
st.sidebar.button("Chinese" if lang=="en" else "English", use_container_width=True, on_click=lambda: st.session_state.update(lang="zh" if st.session_state.lang=="en" else "en"))
st.sidebar.header(t("sb.geometry", lang))
sec_labels = [t("sec.c", lang), t("sec.z", lang)]
section_type = SectionType.C if st.sidebar.selectbox(t("sec.type", lang), sec_labels, index=0)==t("sec.c", lang) else SectionType.Z
section_name = st.sidebar.selectbox(t("sec.designation", lang), get_section_list(section_type), index=min(11, len(get_section_list(section_type))-1))
steel_options = {g[0]: g[1] for g in get_steel_grades_list()}
steel_grade = steel_options[st.sidebar.selectbox(t("sec.steel", lang), list(steel_options.keys()), index=2)]
c1,c2 = st.sidebar.columns(2)
with c1:
    span = st.number_input(t("sec.span", lang), 3.0, 24.0, 6.0, 0.5)
    spacing = st.number_input(t("sec.spacing", lang), 0.5, 5.0, 1.5, 0.1)
with c2:
    roof_pitch = st.number_input(t("sec.pitch", lang), 0.0, 45.0, 3.0, 1.0)
sag_opts = enum_translations(SagBarArrangement, lang, "sec.sag.")
sag_idx = st.sidebar.selectbox(t("sec.sagbar", lang), range(len(sag_opts)), format_func=lambda i: sag_opts[i][0], index=1)
sag_bar = sag_opts[sag_idx][1]
st.sidebar.divider()
st.sidebar.header(t("sb.loads", lang))
dead_load_roof = st.sidebar.number_input(t("load.roof_dead", lang), 0.0, 3.0, 0.15, 0.05)
imposed_load = st.sidebar.number_input(t("load.imposed", lang), 0.0, 3.0, 0.6, 0.1)
st.sidebar.subheader(t("sb.wind", lang))
wind_opts = enum_translations(WindZone, lang, "wz.")
wz_idx = st.sidebar.selectbox(t("load.wind_zone", lang), range(len(wind_opts)), format_func=lambda i: wind_opts[i][0], index=2)
wind_zone = wind_opts[wz_idx][1]
wind_velocity = WIND_VELOCITY_MAP.get(wind_zone, 26.0)
if wind_zone == WindZone.CUSTOM:
    wind_velocity = st.sidebar.number_input(t("load.wind_speed", lang), 10.0, 50.0, 26.0)
terr_opts = enum_translations(TerrainCategory, lang, "terrain.")
terr_idx = st.sidebar.selectbox(t("load.terrain", lang), range(len(terr_opts)), format_func=lambda i: terr_opts[i][0], index=2)
terrain = terr_opts[terr_idx][1]
cw1,cw2 = st.sidebar.columns(2)
with cw1:
    build_h = st.number_input(t("load.eaves_h", lang), 3.0, 60.0, 10.0, 1.0)
with cw2:
    build_w = st.number_input(t("load.building_w", lang), 6.0, 100.0, 30.0, 5.0)
roof_opts = enum_translations(RoofType, lang, "roof.")
roof_idx = st.sidebar.selectbox(t("load.roof_type", lang), range(len(roof_opts)), format_func=lambda i: roof_opts[i][0], index=2)
roof_type = roof_opts[roof_idx][1]
zone_labels = [t("zone.F",lang),t("zone.G",lang),t("zone.H",lang),t("zone.I",lang)]
zone_idx = st.sidebar.selectbox(t("load.roof_zone", lang), range(4), format_func=lambda i: zone_labels[i], index=2)
roof_zone_code = ["F","G","H","I"][zone_idx]
st.sidebar.subheader(t("sb.snow", lang))
snow_opts = enum_translations(SnowLoadZone, lang, "sz.")
sz_idx = st.sidebar.selectbox(t("load.snow_zone", lang), range(len(snow_opts)), format_func=lambda i: snow_opts[i][0], index=1)
snow_zone = snow_opts[sz_idx][1]
snow_load_sk = SNOW_LOAD_MAP.get(snow_zone, 1.0)
if snow_zone == SnowLoadZone.CUSTOM:
    snow_load_sk = st.sidebar.number_input(t("load.snow_custom", lang), 0.0, 5.0, 1.0, 0.1)

inp = PDI(section_type=section_type,section_name=section_name,steel_grade=steel_grade,span=span,spacing=spacing,roof_pitch=roof_pitch,sag_bar=sag_bar,dead_load_roof=dead_load_roof,imposed_load=imposed_load,wind_zone=wind_zone,wind_velocity_custom=wind_velocity,terrain_category=terrain,building_height=build_h,building_width=build_w,roof_type=roof_type,wind_zone_roof=roof_zone_code,snow_zone=snow_zone,snow_load_custom=snow_load_sk)
res = run_design_check(inp)

st.title(t("page.title", lang))
st.markdown(f"##### {t('page.subtitle', lang)}")
t1,t2,t3 = st.tabs([t("page.tab1", lang),t("page.tab2", lang),t("page.tab3", lang)])

with t1:
    cc, cs = st.columns([3,2])
    items_ur = [(t("res.bending_down",lang),res.ur_bending_down),(t("res.ltb_uplift",lang),res.ur_bending_uplift),(t("res.shear",lang),res.ur_shear),(t("res.bs_comb",lang),res.ur_combined),(t("res.deflection",lang),res.ur_deflection)]
    with cc:
        st.subheader(t("res.title_ur",lang))
        colors = ["#e74c3c" if v>1 else "#f39c12" if v>0.8 else "#27ae60" for _,v in items_ur]
        fig = go.Figure(); fig.add_trace(go.Bar(x=[n for n,_ in items_ur],y=[v*100 for _,v in items_ur],marker_color=colors,text=[f"{v*100:.1f}%" for _,v in items_ur],textposition="auto"))
        fig.add_hline(y=100,line_dash="dash",line_color="#e74c3c",opacity=0.7)
        fig.update_layout(yaxis_title=t("chart.util_y",lang),height=350,margin=dict(l=10,r=10,t=10,b=80),showlegend=False)
        st.plotly_chart(fig,use_container_width=True)
        st.subheader(t("res.title_moment",lang))
        fig2 = go.Figure(); xs = [i*span/40 for i in range(41)]
        fig2.add_trace(go.Scatter(x=xs,y=[4*res.M_ed_down*x/span*(1-x/span) for x in xs],mode="lines",name=f"{t('res.down',lang)} M_ed={res.M_ed_down:.2f}kNm"))
        fig2.add_trace(go.Scatter(x=xs,y=[-4*abs(res.M_ed_uplift)*x/span*(1-x/span) for x in xs],mode="lines",name=f"{t('res.uplift',lang)} M_ed={abs(res.M_ed_uplift):.2f}kNm",line=dict(dash="dash",color="#e74c3c")))
        fig2.add_hline(y=0,line_color="#888",line_width=1)
        fig2.update_layout(height=250,margin=dict(l=10,r=10,t=10,b=40),xaxis_title=t("chart.span_x",lang),yaxis_title=t("chart.moment_y",lang),legend=dict(orientation="h",y=1.12))
        st.plotly_chart(fig2,use_container_width=True)
    with cs:
        st.subheader(t("res.verdict",lang))
        if res.is_ok: st.success(t("res.pass",lang).format(res.max_ur))
        else: st.error(t("res.fail",lang).format(res.max_ur))
        st.markdown(f"**{t('res.section',lang)}:** {section_name}")
        st.markdown(f"**{t('res.steel',lang)}:** {steel_grade.value} (fy={get_steel_props(steel_grade)['fy']} MPa)")
        st.markdown(f"**{t('res.span_spacing',lang)}:** {span:.1f}m / {spacing:.1f}m")
        st.markdown(f"**{t('res.sag',lang)}:** {sag_opts[sag_idx][0]}")
        st.markdown(f"**{t('res.loads',lang)}**")
        for k,v in [("gk",res.gk),("qk",res.qk_imp),("sk",res.qk_snow),("wk",res.qk_wind)]:
            st.markdown(f"- {_t(f'res.{k}',lang)}={v:.3f} kN/m")
        st.markdown(f"**{t('res.resistance',lang)}**")
        for k,v in [("mc_rd",res.Mc_Rd),("mb_rd",res.Mb_Rd),("vb_rd",res.Vb_Rd)]:
            st.markdown(f"- {_t(f'res.{k}',lang)} = {v:.2f} kNm")
        st.markdown(f"**{t('res.utilisation',lang)}**")
        for label,val in items_ur:
            st.markdown(f"- **{label}**: {val:.1%} ({t('res.pass_short',lang) if val<=1.0 else t('res.fail_short',lang)})")
        st.markdown(f"- {t('res.delta',lang)}: {res.delta_actual:.1f} / {res.delta_limit:.1f} mm")

with t2:
    sec = get_full_section_properties(section_type,section_name,steel_grade); steel = get_steel_props(steel_grade)
    ca,cb = st.columns(2)
    with ca:
        st.markdown(f"**{t('secprop.gross',lang)}**")
        for k,v in [("h",f"{sec.h:.1f}mm"),("b",f"{sec.b:.1f}mm"),("c",f"{sec.c:.1f}mm"),("t",f"{sec.t:.2f}mm"),("A",f"{sec.A:.0f}mm\u00b2"),("Iy",f"{sec.Iy:.0f}mm\u2074"),("Wy,el",f"{sec.Wy_el:.0f}mm\u00b3"),("It",f"{sec.It:.0f}mm\u2074"),("Mass",f"{sec.mass_per_m:.2f}kg/m")]:
            st.markdown(f"- **{k}**: {v}")
    with cb:
        st.markdown(f"**{t('secprop.effective',lang)}**")
        if sec.Weff_y_com and sec.Weff_y_ten: st.markdown(f"- Weff,y: {sec.Weff_y_com:.0f} / {sec.Weff_y_ten:.0f} mm\u00b3\n- Iy,eff: {sec.Iy_eff:.0f} mm\u2074")
        else: st.markdown(f"*{t('secprop.not_computed',lang)}*")
        st.markdown(f"**{t('secprop.material',lang)}**")
        for k in ["fy","fu","E","G","epsilon","gamma_M0","gamma_M1"]: st.markdown(f"- **{k}**: {get_steel_props(steel_grade)[k]}")

with t3:
    if lang=="zh": st.markdown("**依据规范**\n- EN 1993-1-3:2006\n- EN 1993-1-5:2006\n- EN 1991\n- EN 1990\n\n**验算内容**\n1. 抗弯承载力\n2. LTB（风吸力）\n3. 抗剪\n4. 弯剪组合\n5. 挠度\n\n**荷载组合**\n- 向下: 1.35G+1.5Q+psi0*S\n- 向上: 1.0G+1.5W\n\n**简化假定**\n- 简支梁\n- 拉条完全约束\n- 屋面板提供稳定")
    else: st.markdown("**Reference Standards**\n- EN 1993-1-3:2006\n- EN 1993-1-5:2006\n- EN 1991\n- EN 1990\n\n**Checks**\n1. Bending resistance\n2. LTB (uplift)\n3. Shear\n4. Combined\n5. Deflection\n\n**Load Combinations**\n- Down: 1.35G+1.5Q+psi0*S\n- Uplift: 1.0G+1.5W\n\n**Limitations**\n- Simply supported\n- Sag bars = full restraint\n- Sheeting provides stability")
    st.info(t("notes.info",lang))

with st.expander(t("page.detail",lang)):
    sec_d = get_full_section_properties(section_type, section_name, steel_grade)
    steel_d = get_steel_props(steel_grade)
    st.text(format_design_summary(res, lang, inp, sec_d, steel_d))
st.markdown(f"<small>{t('page.footer',lang)}</small>",unsafe_allow_html=True)