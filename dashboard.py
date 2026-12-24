import html
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit.components.v1 as components
from io import BytesIO

import review,base64
from pathlib import Path
st.set_page_config(page_title="清源 · 公益影像研究",layout="wide",initial_sidebar_state="auto")
# Keep the review queue intact while Streamlit removes hidden widgets.
_asset_keys=('assetset','assetplatform','assetstate','assetorder','assetlayout','assetquery','assetview')
for _key in _asset_keys:
    if _key in st.session_state:
        st.session_state[_key]=st.session_state[_key]
def reset_assets():
    st.session_state.update(assetquery='',assetset='判定变化',assetplatform='全部平台',
                            assetstate='全部进度',assetorder='文件顺序',offset=0)

def icon(n):
    return 'data:image/svg+xml;base64,'+base64.b64encode(Path('icons/'+n+'.svg').read_bytes()).decode()
st.markdown("""<style>
[data-testid=stToolbarActions],[data-testid=stAppDeployButton],.stDeployButton{display:none!important}
.stApp{color:#163a31;background:#fcfdfb}
[data-testid=stSidebar]{background:#edf3ef;border-right:1px solid #dce7e0}
[data-testid=stSidebar] button{border:none;justify-content:flex-start;background:transparent;font-weight:500;color:#243d36;padding:13px 16px}
[data-testid=stSidebar] button:disabled{opacity:1;color:#155f49;background:#fff}
[data-testid=stSidebar] button p{font-size:15px}
[data-testid=stSidebar] [data-testid=stVerticalBlock]{gap:6px}
[data-testid=stMainBlockContainer]{padding:4.5rem 5vw 5rem;max-width:1430px}
.stApp h1{font-size:32px;letter-spacing:-.6px;font-weight:600}
.stApp h2,.stApp h3{font-weight:550;letter-spacing:0}
.stApp h3{font-size:21px}
.stApp hr{margin:8px 0;border-color:#dce5de}
[data-testid=stMetricValue]{font-size:30px;font-weight:500}
[data-testid=stMetricLabel] p{color:#526b60;font-size:14px}
[data-testid=stVideo] video{max-height:440px;background:#132521}
@media(max-width:700px){[data-testid=stMainBlockContainer]{padding:4rem 18px}.stApp h1{font-size:26px}}
</style>""",unsafe_allow_html=True)
CSV_FILE = "sample.csv"

@st.cache_data
def load_data():
    return pd.read_csv(CSV_FILE)

def init_session_state():
    if "human_labels" not in st.session_state:
        st.session_state.human_labels = {}
    if "human_notes" not in st.session_state:
        st.session_state.human_notes = {}
    if "reviewed" not in st.session_state:
        st.session_state.reviewed = {}
    if "page" not in st.session_state:
        st.session_state.page = "首页"
    if "selected_ngo_detail" not in st.session_state:
        st.session_state.selected_ngo_detail = None
    if "ngo_page_platform" not in st.session_state:
        st.session_state.ngo_page_platform = "全部"
    if "ngo_detail_video_sort" not in st.session_state:
        st.session_state.ngo_detail_video_sort = "默认排序"
    if "selected_video_id" not in st.session_state:
        st.session_state.selected_video_id = None
    if "scroll_to_top_nonce" not in st.session_state:
        st.session_state.scroll_to_top_nonce = 0
    if "scroll_to_top_rendered" not in st.session_state:
        st.session_state.scroll_to_top_rendered = -1

def trigger_scroll_to_top():
    st.session_state.scroll_to_top_nonce += 1

def render_scroll_to_top():
    if st.session_state.scroll_to_top_nonce == st.session_state.scroll_to_top_rendered:
        return
    script = """
        <script>
        const root = window.parent.document;
        const scrollTopNow = () => {
            const anchor = root.getElementById('page-top');
            if (anchor) {
                anchor.scrollIntoView({block: 'start'});
            }
            window.parent.scrollTo(0, 0);
            root.documentElement.scrollTop = 0;
            root.body.scrollTop = 0;
            root.querySelectorAll('[data-testid="stAppViewContainer"] section.main, section.main, .main').forEach((node) => {
                node.scrollTop = 0;
            });
        };
        scrollTopNow();
        setTimeout(scrollTopNow, 60);
        setTimeout(scrollTopNow, 180);
        setTimeout(scrollTopNow, 360);
        </script>
    """
    components.html(script + f"<!-- {st.session_state.scroll_to_top_nonce} -->", height=0)
    st.session_state.scroll_to_top_rendered = st.session_state.scroll_to_top_nonce

def save_human_review(video_id, label, note):
    st.session_state.human_labels[video_id] = label
    st.session_state.human_notes[video_id] = note
    st.session_state.reviewed[video_id] = True

def create_pie_chart(values,labels,title,colors=None):
    fig=go.Figure(go.Pie(values=values,labels=labels,hole=.78,sort=False,marker=dict(colors=['#7589ff','#394366']),textinfo='none',hovertemplate='%{label} · %{value} 条<extra></extra>'))
    fig.update_layout(title=dict(text=title,x=.5),paper_bgcolor="rgba(0,0,0,0)",height=230,margin=dict(t=46,b=20,l=8,r=8),showlegend=False,annotations=[dict(text=f'{values[0]/sum(values):.1%}<br>一致',font=dict(size=16,color='#e3e5e9'),showarrow=False)])
    return fig

def render_sidebar():
    with st.sidebar:
        st.markdown(f'<div style="display:flex;align-items:center;gap:12px;margin:0 0 36px"><img src="{icon("scan-eye")}" width="32"><b style="font-size:24px">清源</b></div>',unsafe_allow_html=True)
        st.caption('公益组织内容一致性研究')
        for page,label,img in [('首页','素材库','chart-bar'),('NGO组织','组织档案','building-2'),('复核','视频复核','film'),('视频详情','判定详情','clipboard-list')]:
            st.markdown(f'<style>.st-key-nav{img} button:before{{content:"";width:18px;height:18px;margin-right:10px;background:center/contain no-repeat url("{icon(img)}")}}</style>',unsafe_allow_html=True)
            if st.button(label,key='nav'+img,disabled=st.session_state.page==page,width="stretch"):
                st.session_state.page=page
                st.session_state.from_overview=False
                if page=='NGO组织':st.session_state.selected_ngo_detail=None
                trigger_scroll_to_top()
                st.rerun()

def cover(i):
    file=Path('covers')/f'{i}.jpg'
    if file.is_file():
        return 'data:image/jpeg;base64,'+base64.b64encode(file.read_bytes()).decode()
    return icon('film')

def open_record(i,df):
    st.session_state.selected_video_id=df.loc[i,'视频ID']
    st.session_state.page='视频详情'
    st.session_state.from_overview=True
    trigger_scroll_to_top()
    st.rerun()

_board = components.declare_component("board_controls", path=str(Path(__file__).resolve().parent / "board"))

def board_switch(label,items,key):
    selected=st.session_state.get(key,items[0])
    return _board(label=label,items="|".join(items),selected=selected,default=selected,key=key)

def render_home_page(df,selected_ngo,selected_platform):
    changed=df[df['模型预测标签']!=df['最终预测标签']]
    with review.connection() as conn:
        checked=dict(conn.execute('select video,label from reviews order by rowid'))
    st.title('素材库')
    st.caption('演示数据 · 机构、摘要和评分均为虚构，仅用于体验复核流程。')
    views=board_switch('视图',['视频素材','平台分布'],'assetview')
    if views=='平台分布':
        st.subheader('平台一致率')
        st.caption('按模型最终判定统计。深绿色代表一致，浅绿色代表不一致。')
        for col,platform,label in zip(st.columns(3),['','douyin','bilibili'],['全部','抖音','哔哩哔哩']):
            sub=df[df.platform==platform] if platform else df
            n=int((sub['最终预测标签']=='一致').sum())
            with col:
                st.plotly_chart(create_pie_chart([n,len(sub)-n],['一致','不一致'],label),width='stretch',theme=None)
                st.write(f'一致 {n:,} 条　不一致 {len(sub)-n:,} 条')
        st.divider()
        st.subheader('推理前后的判定变化')
        st.dataframe(pd.crosstab(df['模型预测标签'],df['最终预测标签'],margins=True,margins_name='合计'),width='stretch')
        return
    with st.container(key='facets'):
        a,b,c,d=st.columns([3,1.65,1.4,1.25])
        query=a.text_input('搜索',placeholder='搜索视频名称或组织',label_visibility='collapsed',key='assetquery')
        bucket=b.selectbox('素材范围',['判定变化','全部视频','有预览帧'],label_visibility='collapsed',key='assetset')
        platform=c.selectbox('平台',['全部平台','抖音','哔哩哔哩'],label_visibility='collapsed',key='assetplatform')
        state=d.selectbox('进度',['全部进度','待复核','已复核'],label_visibility='collapsed',key='assetstate')
    subset=changed if bucket=='判定变化' else df
    if bucket=='有预览帧':subset=subset[subset.index.isin([int(x.stem) for x in Path('covers').glob('*.jpg')])]
    if state!='全部进度':subset=subset[subset['视频ID'].isin(checked)==(state=='已复核')]
    if platform!='全部平台':subset=subset[subset.platform==('douyin' if platform=='抖音' else 'bilibili')]
    if query.strip():subset=subset[subset['视频ID'].str.contains(query.strip(),case=False,regex=False,na=False) | subset.ngo_name.str.contains(query.strip(),case=False,regex=False,na=False)]
    if subset.empty:
        st.info('当前范围内没有匹配素材，请检查搜索词、平台和复核进度。')
        st.button('清除筛选',on_click=reset_assets)
        return

    x,y,z=st.columns([3,1.4,1.1])
    x.caption(f"视频　 /　 {bucket}　　 {len(subset):,} 个文件　 ·　已复核 {subset['视频ID'].isin(checked).sum()}")
    order=y.selectbox('排序',['文件顺序','匹配分升序','匹配分降序'],label_visibility='collapsed',key='assetorder')
    with z: layout=board_switch('布局',['网格','列表'],'assetlayout')
    if order!='文件顺序':subset=subset.sort_values('一致性总分',ascending=order=='匹配分升序')
    slot=(query,state,platform,bucket,layout,order)
    if st.session_state.get('slot')!=slot:st.session_state.update(slot=slot,offset=0)
    n=12 if layout!='列表' else 20
    pages=(len(subset)+n-1)//n
    page=min(st.session_state.get('offset',0),pages-1)
    st.session_state.assetids=list(subset.index)
    with st.container(key='listassets' if layout=='列表' else 'gridassets'):
        for i,r in subset.iloc[page*n:page*n+n].iterrows():
            vid=r['视频ID']
            name=review.label_for(vid.removeprefix(r.ngo_name+'_'))
            poster=cover(i)
            missing='placeholder' if 'svg+xml' in poster else 'still'
            with st.container(key='assetfile'+str(i)):
                status='已复核' if vid in checked else '待复核'
                st.markdown(f'<div class="thumb"><img class="{missing}" src="{poster}" alt=""><span>{r.platform}</span></div>',unsafe_allow_html=True)
                if st.button(name or vid,key='take'+str(i),help=name,width='stretch'):open_record(i,df)
                st.caption(f"{r.ngo_name}　 ·　{status}")
    with st.container(horizontal=True):
        if st.button('上一页',disabled=page==0):st.session_state.offset=page-1;trigger_scroll_to_top();st.rerun()
        st.caption(f'第 {page+1} / {pages} 页')
        if st.button('下一页',disabled=page+1==pages):st.session_state.offset=page+1;trigger_scroll_to_top();st.rerun()

def render_ngo_page(df, selected_ngo, selected_platform):
    filtered_df = df.copy()
    if selected_ngo != "全部":
        filtered_df = filtered_df[filtered_df["ngo_name"] == selected_ngo]
    if selected_platform != "全部":
        platform_map = {"抖音": "douyin", "bilibili": "bilibili"}
        platform_value = platform_map.get(selected_platform, selected_platform)
        filtered_df = filtered_df[filtered_df["platform"] == platform_value]
    
    if len(filtered_df) == 0:
        st.warning("没有找到匹配的数据")
        return
    
    st.title("组织档案")
    st.markdown("---")
    
    if st.session_state.selected_ngo_detail:
        render_ngo_detail(st.session_state.selected_ngo_detail, filtered_df)
        return
    
    col1, = st.columns(1)
    with col1:
        
        platform_filter = st.radio("选择平台", ["全部", "抖音", "bilibili"], 
                                   horizontal=True,index=["全部", "抖音", "bilibili"].index(st.session_state.ngo_page_platform))
        if platform_filter != st.session_state.ngo_page_platform:
            st.session_state.ngo_page_platform = platform_filter
            st.rerun()
    
    ngo_filtered_df = filtered_df.copy()
    if platform_filter != "全部":
        platform_map = {"抖音": "douyin", "bilibili": "bilibili"}
        platform_value = platform_map.get(platform_filter, platform_filter)
        ngo_filtered_df = ngo_filtered_df[ngo_filtered_df["platform"] == platform_value]
    
    if len(ngo_filtered_df) == 0:
        st.warning("该平台下没有数据")
        return
    
    ngo_stats = ngo_filtered_df.groupby("ngo_name").agg({
        "视频ID": "count",
        "一致性总分": "mean",
        "最终预测标签": lambda x: (x == "不一致").sum() / len(x) * 100
    }).reset_index()
    ngo_stats.columns = ["NGO名称", "视频数量", "平均一致性总分", "不一致比例(%)"]
    
    st.markdown(f"### {platform_filter}平台概览")
    
    total_count = len(ngo_filtered_df)
    consistent_count = len(ngo_filtered_df[ngo_filtered_df["最终预测标签"] == "一致"])
    inconsistent_count = len(ngo_filtered_df[ngo_filtered_df["最终预测标签"] == "不一致"])
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("视频总数", f"{total_count}")
    with col2:
        st.metric("一致视频", f"{consistent_count}", help=f"占比 {consistent_count/total_count*100:.1f}%" if total_count > 0 else "0%")
    with col3:
        st.metric("不一致视频", f"{inconsistent_count}", help=f"占比 {inconsistent_count/total_count*100:.1f}%" if total_count > 0 else "0%")
    with col4:
        st.metric("平均一致性总分", f"{ngo_filtered_df['一致性总分'].mean():.3f}")
    
    if platform_filter == "全部":
        col1, col2, col3 = st.columns(3)
        
        with col1:
            fig = create_pie_chart([consistent_count, inconsistent_count], ["一致", "不一致"], f"{platform_filter}平台总体")
            st.plotly_chart(fig, width="stretch", theme=None)
        
        douyin_df = ngo_filtered_df[ngo_filtered_df["platform"] == "douyin"]
        bilibili_df = ngo_filtered_df[ngo_filtered_df["platform"] == "bilibili"]
        
        with col2:
            if len(douyin_df) > 0:
                dy_consistent = len(douyin_df[douyin_df["最终预测标签"] == "一致"])
                dy_inconsistent = len(douyin_df[douyin_df["最终预测标签"] == "不一致"])
                fig = create_pie_chart([dy_consistent, dy_inconsistent], ["一致", "不一致"], "抖音")
                st.plotly_chart(fig, width="stretch", theme=None)
            else:
                st.info("无抖音数据")
        
        with col3:
            if len(bilibili_df) > 0:
                bl_consistent = len(bilibili_df[bilibili_df["最终预测标签"] == "一致"])
                bl_inconsistent = len(bilibili_df[bilibili_df["最终预测标签"] == "不一致"])
                fig = create_pie_chart([bl_consistent, bl_inconsistent], ["一致", "不一致"], "B站")
                st.plotly_chart(fig, width="stretch", theme=None)
            else:
                st.info("无B站数据")
    else:
        col1, = st.columns(1)
        with col1:
            fig = create_pie_chart([consistent_count, inconsistent_count], ["一致", "不一致"], f"{platform_filter}平台")
            st.plotly_chart(fig, width="stretch", theme=None)
    
    st.markdown("---")
    st.subheader("NGO对比分析")
    
    fig = px.bar(
        ngo_stats, 
        x="NGO名称", 
        y="平均一致性总分",
        title="各NGO平均一致性总分",
        color="平均一致性总分",
        color_continuous_scale=[[0, "#deeee6"], [0.5, "#4f9a82"], [1, "#125741"]]
    )
    fig.update_traces(
        marker_line_color="#FFFFFF",
        marker_line_width=2,
        hovertemplate='<b>%{x}</b><br>平均一致性总分: %{y:.3f}<extra></extra>'
    )
    fig.update_layout(
        yaxis_range=[0, 1],
        height=450,
        margin=dict(t=60, b=40, l=50, r=30),
        title=dict(
            font=dict(
                size=16,
                family="-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif",
                color="#eeeeee",
                
            )
        ),
        xaxis=dict(
            title_font=dict(
                family="-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif",
                color="#b7bac4",
                size=12
            ),
            tickfont=dict(
                family="-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif",
                color="#b7bac4",
                size=11
            )
        ),
        yaxis=dict(
            title_font=dict(
                family="-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif",
                color="#b7bac4",
                size=12
            ),
            tickfont=dict(
                family="-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif",
                color="#b7bac4",
                size=11
            )
        ),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(
            family="-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif"
        )
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor='rgba(0,0,0,0.05)')
    st.plotly_chart(fig, width="stretch", theme=None)
    
    fig2 = px.bar(
        ngo_stats,
        x="NGO名称",
        y="不一致比例(%)",
        title="各NGO不一致视频占比",
        color="不一致比例(%)",
        color_continuous_scale=[[0, "#deeee6"], [0.5, "#4f9a82"], [1, "#125741"]]
    )
    fig2.update_traces(
        marker_line_color="#FFFFFF",
        marker_line_width=2,
        hovertemplate='<b>%{x}</b><br>不一致比例: %{y:.1f}%<extra></extra>'
    )
    fig2.update_layout(
        height=450,
        margin=dict(t=60, b=40, l=50, r=30),
        title=dict(
            font=dict(
                size=16,
                family="-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif",
                color="#eeeeee",
                
            )
        ),
        xaxis=dict(
            title_font=dict(
                family="-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif",
                color="#b7bac4",
                size=12
            ),
            tickfont=dict(
                family="-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif",
                color="#b7bac4",
                size=11
            )
        ),
        yaxis=dict(
            title_font=dict(
                family="-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif",
                color="#b7bac4",
                size=12
            ),
            tickfont=dict(
                family="-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif",
                color="#b7bac4",
                size=11
            )
        ),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(
            family="-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif"
        )
    )
    fig2.update_xaxes(showgrid=False)
    fig2.update_yaxes(gridcolor='rgba(0,0,0,0.05)')
    st.plotly_chart(fig2, width="stretch", theme=None)
    
    st.markdown("---")
    col1, col2 = st.columns([3, 1])
    with col1:
        st.markdown(f"### {platform_filter}平台NGO组织列表")
    with col2:
        st.markdown("#### 排序方式")
        sort_option = st.selectbox("排序方式", ["默认排序", "按不一致比例从高到低", "按不一致比例从低到高", "按视频数量从多到少", "按视频数量从少到多", "按平均一致性总分从高到低", "按平均一致性总分从低到高"], label_visibility="hidden")
    
    if sort_option == "按不一致比例从高到低":
        ngo_stats = ngo_stats.sort_values("不一致比例(%)", ascending=False)
    elif sort_option == "按不一致比例从低到高":
        ngo_stats = ngo_stats.sort_values("不一致比例(%)", ascending=True)
    elif sort_option == "按视频数量从多到少":
        ngo_stats = ngo_stats.sort_values("视频数量", ascending=False)
    elif sort_option == "按视频数量从少到多":
        ngo_stats = ngo_stats.sort_values("视频数量", ascending=True)
    elif sort_option == "按平均一致性总分从高到低":
        ngo_stats = ngo_stats.sort_values("平均一致性总分", ascending=False)
    elif sort_option == "按平均一致性总分从低到高":
        ngo_stats = ngo_stats.sort_values("平均一致性总分", ascending=True)
    
    query=st.text_input('查找组织',placeholder='输入组织名称')
    if query:ngo_stats=ngo_stats[ngo_stats['NGO名称'].str.contains(query,regex=False,na=False)]
    if ngo_stats.empty:
        st.info('未找到符合条件的组织')
        return
    for _,row in ngo_stats.iterrows():
        a,b,c,d,e=st.columns([4,1,2,2,1.5])
        a.write(row['NGO名称'])
        b.caption(str(row['视频数量'])+' 条')
        c.caption(f"匹配分 {row['平均一致性总分']:.3f}")
        d.caption(f"不一致 {row['不一致比例(%)']:.1f}%")
        if e.button('查看详情',key='btn_'+row['NGO名称']):
            st.session_state.selected_ngo_detail=row['NGO名称']
            trigger_scroll_to_top()
            st.rerun()

def render_ngo_detail(ngo_name, filtered_df):
    ngo_df = filtered_df[filtered_df["ngo_name"] == ngo_name]
    
    if st.button("返回NGO列表"):
        st.session_state.selected_ngo_detail = None
        trigger_scroll_to_top()
        st.rerun()
    
    st.markdown(f"## {ngo_name} 详细介绍")
    st.markdown("---")
    
    total = len(ngo_df)
    consistent = len(ngo_df[ngo_df["最终预测标签"] == "一致"])
    inconsistent = len(ngo_df[ngo_df["最终预测标签"] == "不一致"])
    avg_score = ngo_df["一致性总分"].mean()
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("视频总数", total)
    with col2:
        st.metric("一致视频", consistent, help=f"占比 {consistent/total*100:.1f}%" if total > 0 else "0%")
    with col3:
        st.metric("不一致视频", inconsistent, help=f"占比 {inconsistent/total*100:.1f}%" if total > 0 else "0%")
    with col4:
        st.metric("平均一致性总分", f"{avg_score:.3f}")
    
    col1, = st.columns(1)
    with col1:
        fig = create_pie_chart([consistent, inconsistent], ["一致", "不一致"], "一致性分布")
        st.plotly_chart(fig, width="stretch", theme=None)
    
    st.markdown("---")
    st.markdown("### 视频列表")
    
    col1, col2 = st.columns([3, 1])
    with col1:
        st.markdown("#### 筛选")
        show_inconsistent_only = st.checkbox("只显示不一致视频", value=False, key="ngo_detail_filter")
    with col2:
        st.markdown("#### 排序方式")
        st.caption(" ")
        video_sort = st.selectbox(
            "排序方式",
            ["默认排序", "按一致性总分从高到低", "按一致性总分从低到高"],
            index=["默认排序", "按一致性总分从高到低", "按一致性总分从低到高"].index(st.session_state.ngo_detail_video_sort),
            key="ngo_detail_video_sort_sel",
            label_visibility="hidden"
        )
        if video_sort != st.session_state.ngo_detail_video_sort:
            st.session_state.ngo_detail_video_sort = video_sort
            st.rerun()
    
    display_df = ngo_df.copy()
    if show_inconsistent_only:
        display_df = display_df[display_df["最终预测标签"] == "不一致"]
    
    if video_sort == "按一致性总分从高到低":
        display_df = display_df.sort_values("一致性总分", ascending=False)
    elif video_sort == "按一致性总分从低到高":
        display_df = display_df.sort_values("一致性总分", ascending=True)
    
    with review.connection() as conn:
        notes=dict(conn.execute('select video,label from reviews order by rowid'))
    if display_df.empty:st.info('没有匹配的视频')
    for i,row in display_df.iterrows():
        vid=row['视频ID']
        a,b,c,d=st.columns([5,2,2,1.5])
        a.text(review.label_for(vid.removeprefix(ngo_name+'_')))
        b.caption(f"{row['platform']}  {row['一致性总分']:.3f}")
        c.caption(row['最终预测标签']+(' / 人审 '+notes[vid] if vid in notes else ''))
        if d.button('查看详情',key=f'video_{i}'):
            st.session_state.selected_video_id=vid
            st.session_state.page='视频详情'
            trigger_scroll_to_top()
            st.rerun()

def render_video_detail_page(video_id, df):
    video_data=df[df['视频ID']==video_id].iloc[0]
    ids=st.session_state.get('assetids',[])
    with st.container(horizontal=True,key='filmcontrols'):
        if st.button("返回"):
            st.session_state.selected_video_id=None
            st.session_state.page="首页" if st.session_state.pop("from_overview",False) else "NGO组织"
            trigger_scroll_to_top()
            st.rerun()
        if video_data.name in ids and st.session_state.get('from_overview'):
            pos=ids.index(video_data.name)
            if st.button('上一个',disabled=pos==0):open_record(ids[pos-1],df)
            st.caption(f'{pos+1} / {len(ids)}')
            if st.button('下一个',disabled=pos+1>=len(ids)):open_record(ids[pos+1],df)
    review.inspect(video_data,df)
    with st.expander("完整判定流程与模型标签"):
        render_model(video_data)

def render_model(video_data):
    col1, col2 = st.columns(2)
    
    with col1:
        with st.container(border=True):
            st.markdown("#### 视频摘要")
            st.text_area("视频摘要", video_data["视频摘要"], height=120, key="summary", disabled=True)
        
        with st.container(border=True):
            st.markdown("#### 视频标签")
            st.text_area("视频标签", str(video_data["视频标签"]), height=100, key="tags", disabled=True)
    
    with col2:
        with st.container(border=True):
            st.markdown("#### NGO组织标签")
            ngo_summary_val = video_data["NGO职能summary"]
            st.text_area("NGO组织标签", ngo_summary_val if pd.notna(ngo_summary_val) and ngo_summary_val != "" else "无", height=120, key="ngo_summary", disabled=True)
        
        with st.container(border=True):
            st.markdown("#### 判定流程")
            col_a, col_b, col_c = st.columns(3)
            with col_a:
                st.success(f"模型预测: {video_data['模型预测标签']}")
            with col_b:
                st.warning(f"NLI标签: {video_data['NLI标签']}")
            with col_c:
                final_label = video_data['最终预测标签']
                st.error(f"最终预测: {final_label}")
    
    st.markdown("---")
    
    # 理由和解释性文本卡片
    with st.container(border=True):
        st.markdown("#### NLI理由")
        nli_reason = video_data["NLI理由"]
        st.text_area("NLI理由", nli_reason if nli_reason != "-" else "无", height=80, key="nli_reason", disabled=True)
    
    with st.container(border=True):
        st.markdown("#### 判定说明")
        explanation = video_data.get("解释性文本", "")
        if pd.notna(explanation) and explanation != "" and explanation != "-":
            st.text_area("判定说明", explanation, height=150, key="explanation", disabled=True)
        else:
            st.text_area("判定说明", "无", height=150, key="explanation", disabled=True)

def main():
    init_session_state()
    df = load_data()
    
    st.markdown('<div id="page-top"></div>', unsafe_allow_html=True)
    st.markdown("<style>"+Path("archive.css").read_text(encoding="utf8")+"</style>",unsafe_allow_html=True)
    st.markdown("<style>"+Path("media.css").read_text(encoding="utf8")+"</style>",unsafe_allow_html=True)
    render_sidebar()
    
    if st.session_state.page == "首页":
        render_home_page(df, "全部", "全部")
    elif st.session_state.page == "NGO组织":
        render_ngo_page(df, "全部", "全部")
    elif st.session_state.page == "复核":
        review.queue(df)
    elif st.session_state.page == "视频详情":
        if st.session_state.selected_video_id:
            render_video_detail_page(st.session_state.selected_video_id, df)
        else:
            st.title("视频详情")
            st.info("从组织档案或视频复核中选择视频，查看该条记录的判定详情。")
            review.queue(df)

    render_scroll_to_top()

if __name__ == "__main__":
    main()

