import os
import dash
from dash import dcc, html, Input, Output, State, dash_table
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
import base64
import io
import re
from pathlib import Path
import warnings
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
warnings.filterwarnings('ignore')

app = dash.Dash(__name__, suppress_callback_exceptions=True)
server = app.server

HEADER_STYLE = {'background': 'linear-gradient(135deg, #C41E3A 0%, #8B0000 100%)', 'padding': '30px 50px', 'boxShadow': '0 4px 12px rgba(196, 30, 58, 0.3)', 'borderBottom': '3px solid #8B0000'}
SIDEBAR_STYLE = {'width': '340px', 'padding': '30px', 'background': 'linear-gradient(180deg, #f8f9fa 0%, #e9ecef 100%)', 'minHeight': 'calc(100vh - 120px)', 'overflowY': 'auto', 'borderRight': '1px solid #dee2e6'}
CARD_STYLE = {'background': 'white', 'padding': '25px', 'borderRadius': '15px', 'boxShadow': '0 4px 6px rgba(0,0,0,0.07)', 'marginBottom': '25px', 'border': '1px solid #f0f0f0'}
STAT_CARD_STYLE = {'background': 'white', 'padding': '30px', 'borderRadius': '15px', 'boxShadow': '0 4px 12px rgba(0,0,0,0.08)', 'textAlign': 'center', 'border': '1px solid #f0f0f0'}

def clean_program_name(name):
    if pd.isna(name):
        return name
    return str(name).replace("(İNGİLİZCE)", "").replace("(INGILIZCE)", "").strip()

def fix_fakulte_name(fak_adi):
    if pd.isna(fak_adi):
        return fak_adi
    fak_str = str(fak_adi)
    fak_clean = re.sub(r'\s*\([^)]*\)', '', fak_str).strip()
    if re.search(r'ÖĞRETMENLİĞİ', fak_clean, re.IGNORECASE):
        return 'EĞİTİM FAKÜLTESİ'
    if re.search(r'MİMARLIK', fak_clean, re.IGNORECASE):
        return 'MİMARLIK FAKÜLTESİ'
    if re.search(r'MÜHENDİSLİĞİ', fak_clean, re.IGNORECASE):
        return 'MÜHENDİSLİK FAKÜLTESİ'
    if re.search(r'BİYOLOJİ|KİMYA|FİZİK|MATEMATİK|TARİH|FELSEFE|SOSYOLOJİ|PSİKOLOJİ|İSTATİSTİK', fak_clean, re.IGNORECASE):
        return 'FEN-EDEBİYAT FAKÜLTESİ'
    if re.search(r'İKTİSAT|İŞLETME|SİYASET|KAMU|ULUSLARARASI', fak_clean, re.IGNORECASE):
        return 'İKTİSADİ VE İDARİ BİLİMLER FAKÜLTESİ'
    if 'FAKÜLTESİ' in fak_clean.upper() or 'FAKÜLTESI' in fak_clean.upper():
        return fak_clean
    return fak_clean



######################################## Column isimlerini normalize ettik daha az duyarlı halde 
def parse_excel(contents, filename):
    try:
        content_type, content_string = contents.split(',')
        decoded = base64.b64decode(content_string)
        if 'xls' in filename.lower():
            df = pd.read_excel(io.BytesIO(decoded))
            
            # SÜTUN İSİMLERİ NORMALİZASYONU
            column_mapping = {
                'Fakülte': 'fakulteAdi',
                'fakulte': 'fakulteAdi',
                'Fakulte': 'fakulteAdi',
                'FAKULTE': 'fakulteAdi',
                'ProgramAdi': 'programAdi',
                'Programadi': 'programAdi',
                'PROGRAMADI': 'programAdi',
                'SIRA': 'Sıra',
                'sira': 'Sıra',
                'OgrenciNo': 'ÖğrenciNo',
                'ogrenciNo': 'ÖğrenciNo',
                'ProgramKod': 'programKodu',
            }
            
            df.columns = [column_mapping.get(col, col) for col in df.columns]
            
            required_cols = ['fakulteAdi', 'programAdi']
            if not all(col in df.columns for col in required_cols):
                missing = [col for col in required_cols if col not in df.columns]
                print(f"Eksik sütunlar: {missing}")
                print(f"Mevcut sütunlar: {list(df.columns)[:10]}...")
                return None
            
            year = None
            for y in [2023, 2024, 2025, 2026, 2027, 2028]:
                if str(y) in filename:
                    year = y
                    break
            if not year:
                print(f"Dosya adında yıl bulunamadı: {filename}")
                return None
            
            df['yil'] = year
            
            df['kampus'] = df['fakulteAdi'].apply(
                lambda x: 'kktc' if pd.notna(x) and 'GÜZELYURT' in str(x).upper() else 'ankara'
            )
            
            print(f"✓ {filename} yüklendi - {len(df)} satır, Yıl: {year}")
            return df
            
        return None
    except Exception as e:
        print(f"Parse hatası ({filename}): {e}")
        return None


def load_logo():
    try:
        if Path('logo.png').exists():
            with open('logo.png', 'rb') as f:
                encoded = base64.b64encode(f.read()).decode()
            return f'data:image/png;base64,{encoded}'
    except:
        pass
    return None    
    
    
    
    
    
def create_stat_card(title, value, icon, color):
    return html.Div([html.Div([html.Div(icon, style={'fontSize': '42px', 'marginBottom': '15px', 'opacity': '0.9'}), html.Div(title, style={'fontSize': '13px', 'color': '#64748b', 'marginBottom': '12px', 'fontWeight': '600', 'textTransform': 'uppercase'}), html.Div(value, style={'fontSize': '36px', 'fontWeight': '800', 'color': color})])], style={**STAT_CARD_STYLE, 'borderLeft': f'4px solid {color}'})

def create_chart_container(title, content):
    if isinstance(content, html.Img):
        chart_content = content
    else:
        chart_content = dcc.Graph(figure=content, config={'displayModeBar': True, 'displaylogo': False})
    return html.Div([html.H3(title, style={'marginBottom': '25px', 'fontSize': '20px', 'fontWeight': '700', 'color': '#1e293b', 'borderLeft': '4px solid #C41E3A', 'paddingLeft': '15px'}), chart_content], style={'background': 'white', 'padding': '30px', 'borderRadius': '15px', 'marginBottom': '25px', 'boxShadow': '0 4px 12px rgba(0,0,0,0.08)', 'border': '1px solid #f0f0f0'})

app.layout = html.Div([
    html.Div([
        html.Div([
            html.Div([
                html.Img(
                    src=load_logo(),
                    style={'height': '100px', 'marginRight': '25px', 'filter': 'drop-shadow(0 2px 4px rgba(0,0,0,0.1))'}
                ) if load_logo() else html.Span("🎓", style={'fontSize': '100px', 'marginRight': '25px'}),
                html.Div([
                    html.H1("Orta Doğu Teknik Üniversitesi", style={'margin': 0, 'color': 'white', 'fontSize': '28px', 'fontWeight': '700', 'lineHeight': '1.2'}),
                    html.H2("YKS Yerleştirme Analiz Sistemi", style={'margin': '5px 0', 'color': 'white', 'fontSize': '24px', 'fontWeight': '600'}),
                    html.P("Ankara ve Kuzey Kıbrıs Kampüsü", style={'margin': '8px 0 0 0', 'color': '#FFE5E5', 'fontSize': '15px'})
                ])
            ], style={'display': 'flex', 'alignItems': 'center', 'flex': '1'}),
            html.Div([
                html.Div([
                    html.Span("●", style={'color': '#4ade80', 'fontSize': '14px', 'marginRight': '8px'}),
                    html.Span("Sistem Aktif", style={'color': 'white', 'fontSize': '14px', 'fontWeight': '600'})
                ], style={'background': 'rgba(255,255,255,0.15)', 'padding': '10px 20px', 'borderRadius': '25px'})
            ])
        ], style={'display': 'flex', 'alignItems': 'center', 'justifyContent': 'space-between'})
    ], style=HEADER_STYLE),

    html.Div([
        html.Div([
            html.Div([
                html.Div([
                    html.Span("📁", style={'fontSize': '24px', 'marginRight': '12px'}),
                    html.H3("Veri Yükleme", style={'margin': 0, 'fontSize': '20px', 'fontWeight': '700', 'color': '#1e293b'})
                ], style={'display': 'flex', 'alignItems': 'center', 'marginBottom': '20px'}),

                dcc.Upload(
                    id='upload-data',
                    children=html.Div([
                        html.Div("📤", style={'fontSize': '48px', 'marginBottom': '15px', 'opacity': '0.7'}),
                        html.Div(
                            'Excel Dosyalarını Sürükleyin',
                            style={'marginBottom': '8px', 'fontSize': '15px', 'fontWeight': '600', 'color': '#475569', 'textAlign': 'center'}
                        ),
                        html.Div(
                            'veya tıklayarak seçin',
                            style={'color': '#94a3b8', 'fontSize': '13px', 'textAlign': 'center'}
                        )
                    ], style={
                        'display': 'flex',
                        'flexDirection': 'column',
                        'alignItems': 'center',
                        'justifyContent': 'center',
                        'height': '100%',
                        'textAlign': 'center'
                    }),
                    style={
                        'width': '100%',
                        'height': '160px',
                        'borderWidth': '2px',
                        'borderStyle': 'dashed',
                        'borderRadius': '12px',
                        'borderColor': '#cbd5e1',
                        'background': 'linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%)',
                        'cursor': 'pointer',
                        'overflow': 'hidden',
                        'display': 'flex',
                        'alignItems': 'center',
                        'justifyContent': 'center',
                        'textAlign': 'center'
                    },
                    multiple=True
                ),

                html.Div(id='upload-status', style={'marginTop': '15px', 'fontSize': '13px', 'fontWeight': '500'})
            ], style=CARD_STYLE),

            html.Div([
                html.Div([
                    html.Span("🔍", style={'fontSize': '24px', 'marginRight': '12px'}),
                    html.H3("Filtreler", style={'margin': 0, 'fontSize': '20px', 'fontWeight': '700', 'color': '#1e293b'})
                ], style={'display': 'flex', 'alignItems': 'center', 'marginBottom': '25px'}),

                html.Label("Kampüs", style={'fontWeight': '600', 'marginBottom': '10px', 'display': 'block', 'color': '#475569', 'fontSize': '14px', 'textTransform': 'uppercase'}),
                dcc.Dropdown(id='kampus-dropdown',
                             options=[{'label': '🏛️ Ankara Kampusu', 'value': 'ankara'},
                                      {'label': '🌍 Kuzey Kıbrıs Kampusu', 'value': 'kktc'}],
                             value='ankara', clearable=False, style={'marginBottom': '25px'}),

                html.Label("Yıllar", style={'fontWeight': '600', 'marginBottom': '10px', 'display': 'block', 'color': '#475569', 'fontSize': '14px', 'textTransform': 'uppercase'}),
                dcc.Dropdown(id='year-dropdown', options=[], value=[], multi=True, placeholder="Yıl seçin...", style={'marginBottom': '25px'}),

                html.Label("Fakülteler", style={'fontWeight': '600', 'marginBottom': '10px', 'display': 'block', 'color': '#475569', 'fontSize': '14px', 'textTransform': 'uppercase'}),
                dcc.Dropdown(id='fakulte-dropdown', options=[], value=[], multi=True, placeholder="Fakülte seçin...", style={'marginBottom': '25px'}),

                html.Label("Bölümler", style={'fontWeight': '600', 'marginBottom': '10px', 'display': 'block', 'color': '#475569', 'fontSize': '14px', 'textTransform': 'uppercase'}),
                dcc.Dropdown(id='program-dropdown', options=[], value=[], multi=True, placeholder="Bölüm seçin...", style={'marginBottom': '25px'}),

                html.Button('🔄 Filtreleri Sıfırla', id='reset-btn', n_clicks=0,
                            style={'width': '100%', 'padding': '12px', 'background': 'linear-gradient(135deg, #e2e8f0 0%, #cbd5e1 100%)', 'border': 'none', 'borderRadius': '10px', 'cursor': 'pointer', 'fontWeight': '600', 'fontSize': '14px', 'color': '#334155'})
            ], style=CARD_STYLE),
        ], style=SIDEBAR_STYLE),

        html.Div([
            html.Div([
                dcc.Tabs(
                    id='section-tabs',
                    value='kontenjan',
                    children=[
                        dcc.Tab(label='📊 Kontenjan Dağılımı', value='kontenjan',
                                style={'padding': '15px 30px', 'fontWeight': '600', 'fontSize': '15px'},
                                selected_style={'padding': '15px 30px', 'fontWeight': '700', 'fontSize': '15px', 'borderTop': '4px solid #C41E3A', 'color': '#C41E3A'}),
                        dcc.Tab(label='📉 Kontenjan Doluluk Durumu', value='doluluk',
                                style={'padding': '15px 30px', 'fontWeight': '600', 'fontSize': '15px'},
                                selected_style={'padding': '15px 30px', 'fontWeight': '700', 'fontSize': '15px', 'borderTop': '4px solid #4facfe', 'color': '#4facfe'}),
                        dcc.Tab(label='📈 Taban Puanı Trendi', value='trend',
                                style={'padding': '15px 30px', 'fontWeight': '600', 'fontSize': '15px'},
                                selected_style={'padding': '15px 30px', 'fontWeight': '700', 'fontSize': '15px', 'borderTop': '4px solid #764ba2', 'color': '#764ba2'}),
                        dcc.Tab(label='🏆 İlk 100 ve İlk 1000 Öğrenci Analizi', value='top',
                                style={'padding': '15px 30px', 'fontWeight': '600', 'fontSize': '15px'},
                                selected_style={'padding': '15px 30px', 'fontWeight': '700', 'fontSize': '15px', 'borderTop': '4px solid #f093fb', 'color': '#f093fb'}),

                        dcc.Tab(label='🎯 İlk Tercih Analizi', value='tercih',
                                style={'padding': '15px 30px', 'fontWeight': '600', 'fontSize': '15px'},
                                selected_style={'padding': '15px 30px', 'fontWeight': '700', 'fontSize': '15px', 'borderTop': '4px solid #FF6B6B', 'color': '#FF6B6B'})
                    ],
                    style={'marginBottom': '30px', 'borderBottom': '2px solid #e2e8f0'}
                )
            ]),
            html.Div(id='main-content', style={'padding': '30px'})
        ], style={'flex': '1', 'overflowY': 'auto', 'background': 'white'})
    ], style={'display': 'flex', 'minHeight': 'calc(100vh - 100px)'}),

    dcc.Store(id='data-store', data={}),
    dcc.Store(id='kontenjan-store', data={})
], style={'fontFamily': '"Inter", sans-serif', 'margin': 0, 'background': '#f8f9fa'})

@app.callback([Output('upload-status', 'children'), Output('data-store', 'data')], Input('upload-data', 'contents'), State('upload-data', 'filename'), prevent_initial_call=True)
def upload_files(list_of_contents, list_of_names):
    if not list_of_contents:
        return html.Div("📋 Lütfen Excel dosyalarını yükleyin"), {}
    try:
        all_data = {}
        years = []
        for content, name in zip(list_of_contents, list_of_names):
            df = parse_excel(content, name)
            if df is not None and 'yil' in df.columns:
                year = int(df['yil'].iloc[0])
                all_data[str(year)] = df.to_dict('records')
                years.append(year)
                print(f"✓ {name} yüklendi ({year})")
        if years:
            status = html.Div([html.Span("✓ ", style={'color': '#22c55e', 'fontSize': '18px'}), html.Span(f"{len(years)} yıl verisi yüklendi")], style={'color': '#22c55e', 'fontWeight': '600', 'padding': '12px', 'background': '#f0fdf4', 'borderRadius': '8px'})
            return status, all_data
        return html.Div("❌ Yüklenemedi"), {}
    except Exception as e:
        print(f"Hata: {e}")
        return html.Div(f"❌ Hata: {e}"), {}

@app.callback([Output('year-dropdown', 'options'), Output('year-dropdown', 'value')], Input('data-store', 'data'), prevent_initial_call=True)
def update_year_dropdown(data):
    if not data:
        return [], []
    years = sorted([int(y) for y in data.keys()])
    return [{'label': str(y), 'value': y} for y in years], years

@app.callback([Output('fakulte-dropdown', 'options'), Output('fakulte-dropdown', 'value')], [Input('data-store', 'data'), Input('year-dropdown', 'value'), Input('kampus-dropdown', 'value')], prevent_initial_call=True)
def update_fakulte_dropdown(data, years, kampus):
    if not data or not years:
        return [], []
    dfs = []
    for year in years:
        if str(year) in data:
            dfs.append(pd.DataFrame(data[str(year)]))
    if not dfs:
        return [], []
    combined = pd.concat(dfs, ignore_index=True)
    combined = combined[combined['kampus'] == kampus]
    fakulteler = sorted([f for f in combined['fakulteAdi'].dropna().unique() if str(f) != 'nan'])
    return [{'label': f, 'value': f} for f in fakulteler], fakulteler

@app.callback([Output('program-dropdown', 'options'), Output('program-dropdown', 'value')], [Input('fakulte-dropdown', 'value'), Input('data-store', 'data'), Input('year-dropdown', 'value'), Input('kampus-dropdown', 'value')], prevent_initial_call=True)
def update_program_dropdown(fakulteler, data, years, kampus):
    if not data or not years or not fakulteler:
        return [], []
    dfs = []
    for year in years:
        if str(year) in data:
            dfs.append(pd.DataFrame(data[str(year)]))
    if not dfs:
        return [], []
    combined = pd.concat(dfs, ignore_index=True)
    combined = combined[combined['kampus'] == kampus]
    combined = combined[combined['fakulteAdi'].isin(fakulteler)]
    programs = sorted([p for p in combined['programAdi'].dropna().unique() if str(p) != 'nan'])
    return [{'label': p, 'value': p} for p in programs], []

@app.callback(Output('main-content', 'children'), [Input('section-tabs', 'value'), Input('data-store', 'data'), Input('year-dropdown', 'value'), Input('kampus-dropdown', 'value'), Input('fakulte-dropdown', 'value'), Input('program-dropdown', 'value')])
def render_content(section, data, years, kampus, fakulteler, programs):
    if not data or not years:
        return html.Div([html.Div("📊", style={'fontSize': '100px', 'opacity': '0.3'}), html.H3("Hoşgeldiniz!"), html.P("Sol panelden Excel dosyalarını yükleyin")], style={'textAlign': 'center', 'padding': '100px'})
    dfs = []
    for year in years:
        if str(year) in data:
            dfs.append(pd.DataFrame(data[str(year)]))
    if not dfs:
        return html.Div("Veri yok")
    df = pd.concat(dfs, ignore_index=True)
    df = df[df['kampus'] == kampus]
    if fakulteler:
        df = df[df['fakulteAdi'].isin(fakulteler)]
    if programs:
        df = df[df['programAdi'].isin(programs)]
    if len(df) == 0:
        return html.Div("Filtreye uygun veri yok")
    stats = html.Div([create_stat_card("Toplam Öğrenci", f"{len(df):,}", "👥", "#667eea"), create_stat_card("Fakülte", str(df['fakulteAdi'].nunique()), "🏛️", "#764ba2"), create_stat_card("Bölüm", str(df['programAdi'].nunique()), "📚", "#f093fb"), create_stat_card("Ort. Sıralama", f"{df.get('yerKullanilanBasariSirasi', pd.Series([0])).mean():,.0f}", "🏆", "#4facfe")], style={'display': 'grid', 'gridTemplateColumns': 'repeat(4, 1fr)', 'gap': '25px', 'marginBottom': '40px'})
    content = [stats]
    if section == 'kontenjan':
        content.extend(create_kontenjan_charts(df, years, kampus))
    elif section == 'trend':
        content.extend(create_trend_charts(df, years, kampus))
    elif section == 'top':
        content.extend(create_top_analysis(df, years, kampus))
    elif section == 'doluluk':
        if kampus == 'kktc':
            content.append(create_kontenjan_input_interface(df, years, kampus))
        else:
            content.append(html.Div("Bu analiz sadece Kuzey Kıbrıs Kampüsü için mevcuttur.", style={'textAlign': 'center', 'padding': '100px', 'color': '#94a3b8', 'fontSize': '18px'}))
    elif section == 'tercih':
        content.extend(create_tercih_analizi(df, years))
    return html.Div(content)

######################################################################################################################################################################################################################################



def create_kontenjan_input_interface(df, years, kampus):
    """KKTC kampüsü için kontenjan giriş arayüzü"""
    df_kktc = df.copy()
    df_kktc['kontenjan_turu'] = df_kktc['programAdi'].str.extract(r'\((BURSLU|ÜCRETLİ|%50 İNDİRİMLİ)\)', expand=False)
    df_kktc['programAdi_temiz'] = df_kktc['programAdi'].str.replace(r'\s*\((BURSLU|ÜCRETLİ|%50 İNDİRİMLİ)\)', '', regex=True).str.strip()
    
    programs = sorted(df_kktc['programAdi'].dropna().unique())
    
    table_data = []
    for program in programs:
        row = {'Program': program}
        for year in sorted(years):
            row[f'{year}_kontenjan'] = ''
        table_data.append(row)
    
    columns = [{'name': 'Program', 'id': 'Program', 'editable': False}]
    for year in sorted(years):
        columns.append({
            'name': f'{year} Kontenjan', 
            'id': f'{year}_kontenjan',
            'editable': True,
            'type': 'numeric'
        })
    
    return html.Div([
        html.Div([
            html.H3("📝 Kontenjan Verisi Girişi", 
                   style={'color': '#1e293b', 'marginBottom': '20px', 'fontSize': '24px', 'fontWeight': '700'}),
            html.P("Her bölüm için yıllık toplam kontenjan sayılarını giriniz. Sistem, girdiğiniz kontenjanları mevcut yerleşme verileriyle karşılaştırarak doluluk grafiklerini oluşturacaktır.", 
                  style={'color': '#64748b', 'marginBottom': '30px', 'fontSize': '15px', 'lineHeight': '1.6'})
        ]),
        
        html.Div([
            dash_table.DataTable(
                id='kontenjan-input-table',
                columns=columns,
                data=table_data,
                editable=True,
                style_cell={
                    'textAlign': 'left',
                    'padding': '15px',
                    'fontFamily': 'Inter, sans-serif',
                    'fontSize': '14px'
                },
                style_header={
                    'backgroundColor': '#f1f5f9',
                    'fontWeight': '700',
                    'borderBottom': '2px solid #cbd5e1',
                    'color': '#1e293b',
                    'fontSize': '13px',
                    'textTransform': 'uppercase'
                },
                style_data_conditional=[
                    {
                        'if': {'column_editable': True},
                        'backgroundColor': '#fff',
                        'border': '1px solid #e2e8f0'
                    },
                    {
                        'if': {'row_index': 'odd'},
                        'backgroundColor': '#f8fafc'
                    }
                ],
                style_table={
                    'overflowX': 'auto',
                    'borderRadius': '10px',
                    'border': '1px solid #e2e8f0'
                }
            )
        ], style={'marginBottom': '30px'}),
        
        html.Button(
            '📊 Doluluk Grafiğini Oluştur',
            id='generate-doluluk-btn',
            n_clicks=0,
            style={
                'padding': '15px 30px',
                'background': 'linear-gradient(135deg, #C41E3A 0%, #8B0000 100%)',
                'color': 'white',
                'border': 'none',
                'borderRadius': '10px',
                'fontSize': '16px',
                'fontWeight': '600',
                'cursor': 'pointer',
                'width': '100%',
                'boxShadow': '0 4px 12px rgba(196, 30, 58, 0.3)',
                'transition': 'all 0.3s ease'
            }
        ),
        
        html.Div([
            dcc.Checklist(
                id='doluluk-view-modes',
                options=[
                    {'label': 'Kontenjan Doluluk Durumu', 'value': 'classic'},
                    {'label': 'Doluluk Oranı', 'value': 'split'}
                ],
                value=['classic', 'split'],  # ikisini de göster
                inputStyle={'marginRight': '8px'},
                style={'display': 'flex', 'gap': '24px', 'marginTop': '16px'}
            )
        ], style={'marginBottom': '10px'}),
        
        html.Div(id='doluluk-output', style={'marginTop': '40px'})
    ], style={
        'background': 'white',
        'padding': '40px',
        'borderRadius': '15px',
        'boxShadow': '0 4px 12px rgba(0,0,0,0.08)',
        'border': '1px solid #f0f0f0'
    })



@app.callback(
    Output('doluluk-output', 'children'),
    Input('generate-doluluk-btn', 'n_clicks'),
    [State('kontenjan-input-table', 'data'),
     State('data-store', 'data'),
     State('year-dropdown', 'value'),
     State('kampus-dropdown', 'value'),
     State('doluluk-view-modes', 'value')],  # ⬅️ yeni
    prevent_initial_call=True
)
def generate_doluluk_analysis(n_clicks, table_data, data, years, kampus, view_modes):
    if n_clicks == 0 or not table_data or not data or not years:
        return html.Div()

    # veri havuzu (KKTC filtresi üstte zaten)
    dfs = []
    for y in years:
        if str(y) in data:
            dfs.append(pd.DataFrame(data[str(y)]))
    if not dfs:
        return html.Div("Veri yok", style={'color': '#e74c3c', 'padding': '20px', 'textAlign': 'center'})
    df = pd.concat(dfs, ignore_index=True)
    df = df[df['kampus'] == kampus]

    kontenjan_df = pd.DataFrame(table_data)

    charts = []
    for kontenjan_turu in ['BURSLU', '%50 İNDİRİMLİ', 'ÜCRETLİ']:

        # 3a) KLASİK (mevcut) grafiği KORU
        if not view_modes or 'classic' in view_modes:
            classic_imgs = create_doluluk_chart(df, kontenjan_df, years, kontenjan_turu)
            if classic_imgs:
                # eski fonksiyon tek resim döndürüyor olabilir; liste değilse listele
                if isinstance(classic_imgs, str):
                    classic_imgs = [classic_imgs]
                for src in classic_imgs:
                    charts.append(
                        html.Div([html.Img(src=src, style={'width': '100%', 'height': 'auto'})],
                                 style={'background': 'white','padding':'30px','borderRadius':'15px',
                                        'marginBottom':'25px','boxShadow':'0 4px 12px rgba(0,0,0,0.08)',
                                        'border':'1px solid #f0f0f0'})
                    )

        # 3b) YENİ %100 YIĞILMIŞ – 2024/2025 ayrı
        if not view_modes or 'split' in view_modes:
            split_imgs = create_doluluk_chart_split_years(df, kontenjan_df, years, kontenjan_turu)
            for src in split_imgs:
                charts.append(
                    html.Div([html.Img(src=src, style={'width': '100%', 'height': 'auto'})],
                             style={'background': 'white','padding':'30px','borderRadius':'15px',
                                    'marginBottom':'25px','boxShadow':'0 4px 12px rgba(0,0,0,0.08)',
                                    'border':'1px solid #f0f0f0'})
                )

    if not charts:
        return html.Div([
            html.Div("⚠️", style={'fontSize': '60px', 'marginBottom': '20px', 'opacity': '0.5'}),
            html.P("Grafik oluşturulamadı. Kontenjan girişini ve yıl seçimlerini kontrol edin.", style={'fontSize': '16px'})
        ], style={'color': '#e74c3c', 'padding': '50px', 'textAlign': 'center', 'background': '#fef2f2', 'borderRadius': '10px'})

    return html.Div(charts)

######################################################################################################################################################################################################################################

def create_doluluk_chart(df, kontenjan_data, years, kontenjan_turu=None):
    """Kontenjan doluluk grafiğini oluşturur"""
    
    df_work = df.copy()
    
    if kontenjan_turu:
        df_work = df_work[df_work['programAdi'].str.contains(f'\({kontenjan_turu}\)', na=False)]
    
    yerlesen_counts = df_work.groupby(['yil', 'programAdi']).size().reset_index(name='yerlesen')
    
    results = []
    for _, row in kontenjan_data.iterrows():
        program = row['Program']
        
        if kontenjan_turu and f'({kontenjan_turu})' not in program:
            continue
        
        # Program adını temizle - (İNGİLİZCE) kaldır
        program_temiz = program.replace('(İNGİLİZCE)', '').replace('(INGILIZCE)', '').strip()
        
        for year in sorted(years):
            kontenjan_col = f'{year}_kontenjan'
            if kontenjan_col in row and pd.notna(row[kontenjan_col]) and row[kontenjan_col] != '':
                try:
                    toplam_kontenjan = int(float(row[kontenjan_col]))
                except:
                    continue
                
                yerlesen = yerlesen_counts[
                    (yerlesen_counts['yil'] == year) & 
                    (yerlesen_counts['programAdi'] == program)
                ]['yerlesen'].values
                
                yerlesen_sayi = int(yerlesen[0]) if len(yerlesen) > 0 else 0
                bos_sayi = toplam_kontenjan - yerlesen_sayi
                
                results.append({
                    'Program': program_temiz,  # TEMİZ PROGRAM ADI
                    'Yil': year,
                    'Dolu': yerlesen_sayi,
                    'Bos': max(0, bos_sayi),
                    'ToplamKontenjan': toplam_kontenjan
                })
    
    if not results:
        return None
    
    result_df = pd.DataFrame(results)
    
    max_kapasite = result_df.groupby('Program')['ToplamKontenjan'].max().sort_values(ascending=False)
    programs_sorted = max_kapasite.index.tolist()
    
    n_programs = len(programs_sorted)
    n_years = len(years)
    
    fig, ax = plt.subplots(figsize=(14, max(9, n_programs * 0.6)))
    
    y = np.arange(n_programs)
    bar_height = 0.8 / n_years
    
    color_palettes = [
        ("#c0392b", "#e74c3c"),
        ("#f39c12", "#F9D08D"),
        ("#216694", "#5dade2"),
        ("#27ae60", "#52be80"),
        ("#8e44ad", "#a569bd"),
    ]
    
    sorted_years = sorted(years)
    
    for year_idx, year in enumerate(sorted_years):
        year_data = result_df[result_df['Yil'] == year]
        
        dolu_values = []
        bos_values = []
        
        for program in programs_sorted:
            prog_data = year_data[year_data['Program'] == program]
            if len(prog_data) > 0:
                dolu_values.append(prog_data['Dolu'].values[0])
                bos_values.append(prog_data['Bos'].values[0])
            else:
                dolu_values.append(0)
                bos_values.append(0)
        
        offset = (year_idx - n_years/2 + 0.5) * bar_height
        
        c_dark, c_light = color_palettes[year_idx % len(color_palettes)]
        
        bars_dolu = ax.barh(y + offset, dolu_values, bar_height, 
                           label=f'{year} Dolu', color=c_dark)
        
        bars_bos = ax.barh(y + offset, bos_values, bar_height, 
                          left=dolu_values, label=f'{year} Boş', color=c_light)
        
        for bar, val in zip(bars_dolu, dolu_values):
            if val > 0:
                ax.text(bar.get_x() + bar.get_width()/2,
                       bar.get_y() + bar.get_height()/2,
                       f"{val}", ha="center", va="center",
                       color="white", fontsize=9, fontweight="bold")
        
        for bar, val in zip(bars_bos, bos_values):
            if val > 0:
                ax.text(bar.get_x() + bar.get_width()/2,
                       bar.get_y() + bar.get_height()/2,
                       f"{val}", ha="center", va="center",
                       color="black", fontsize=9, fontweight="bold")
    
    max_val = result_df['ToplamKontenjan'].max()
    ax.set_xlim(0, max_val + 5)
    ax.set_yticks(y)
    ax.set_yticklabels(programs_sorted, fontweight="bold", fontsize=10)
    ax.invert_yaxis()
    ax.set_xlabel("Öğrenci Sayısı", fontsize=12, fontweight="bold")
    
    title = "Kontenjan Doluluk Durumu"
    if kontenjan_turu:
        title += f" - {kontenjan_turu}"
    ax.set_title(title, fontsize=14, fontweight="bold", color="#2c3e50", pad=20)
    
    for yi in y:
        ax.hlines(yi + 0.5, 0, max_val + 5,
                 colors="gray", linestyles="dashed", linewidth=0.7, alpha=0.4)
    
    ax.grid(axis='x', alpha=0.3, linestyle='--')
    ax.set_axisbelow(True)
    
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.08), 
             ncols=min(n_years * 2, 6), frameon=True, fontsize=10)
    
    plt.tight_layout()
    
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=300, bbox_inches='tight', facecolor='white')
    buf.seek(0)
    img_base64 = base64.b64encode(buf.read()).decode()
    plt.close(fig)
    
    return f'data:image/png;base64,{img_base64}'

######################################################################################################################################################################################################################################

def create_doluluk_chart_split_years(df, kontenjan_data, years, kontenjan_turu=None):
    """
    KKTC için TÜM YILLARI AYRI AYRI %100 stacked yatay bar olarak döndürür.
    Her yıl için bir base64 PNG üretir ve liste halinde geri verir.
    """
    import io, base64
    import numpy as np
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    
    work = df.copy()
    if kontenjan_turu:
        work = work[work['programAdi'].str.contains(fr'\({kontenjan_turu}\)', na=False)]
    
    # ham veriden yerleşen sayıları (satır sayımı)
    yerlesen = (work.groupby(['yil', 'programAdi']).size()
                .reset_index(name='yerlesen'))
    
    out_imgs = []
    
    # TÜM YILLAR İÇİN DÖNGÜ
    for year in sorted(years):
        rows = []
        kcol = f'{year}_kontenjan'
        
        for _, r in kontenjan_data.iterrows():
            prog = r.get('Program')
            
            if not prog:
                continue
            if kontenjan_turu and f'({kontenjan_turu})' not in prog:
                continue
            if kcol not in r or r[kcol] in ('', None):
                continue
            
            try:
                kont = int(float(r[kcol]))
            except:
                continue
            
            # O yıl için yerleşen sayısını bul
            ys = yerlesen[(yerlesen['yil'] == year) & (yerlesen['programAdi'] == prog)]
            y_sayi = int(ys['yerlesen'].iloc[0]) if len(ys) else 0
            y_sayi = max(0, min(y_sayi, kont))
            bos_sayi = max(0, kont - y_sayi)
            
            # Kontenjan 0 ise atla
            if kont == 0:
                continue
            
            dolu = 100 * y_sayi / kont
            bos = 100 - dolu
            
            # Program adını temizle - (İNGİLİZCE) kaldır
            prog_temiz = prog.replace('(İNGİLİZCE)', '').replace('(INGILIZCE)', '').strip()
            
            rows.append({
                'Program': prog_temiz,  # TEMİZ PROGRAM ADI
                'yerlesen': y_sayi, 
                'bos': bos_sayi,
                'dolu_oran': dolu, 
                'bos_oran': bos
            })
        
        if not rows:
            continue
        
        t = (pd.DataFrame(rows)
             .sort_values('dolu_oran', ascending=True)
             .reset_index(drop=True))
        
        labels = t['Program'].tolist()
        dolu = t['dolu_oran'].to_numpy()
        bos  = t['bos_oran'].to_numpy()
        y_s  = t['yerlesen'].to_numpy()
        b_s  = t['bos'].to_numpy()
        
        h = max(9, 0.5 * len(labels))
        fig, ax = plt.subplots(figsize=(14, h), dpi=220)
        
        b1 = ax.barh(labels, dolu, color="#1f77b4", label=f"{year} Dolu")
        b2 = ax.barh(labels, bos, left=dolu, color="#aec7e8", label=f"{year} Boş")
        
        # --- DOLU etiketleri: her zaman yaz (küçük dilimde de) ---
        for rect, p, n in zip(b1, dolu, y_s):
            pct = int(round(p))
            if pct == 0 or n == 0:
                continue  # 0% (veya 0 kişi) etiketini yazma
            y = rect.get_y() + rect.get_height() / 2
            x = max(p, 3) / 2.0
            ax.text(x, y, f"{pct}%\n({int(n)})",
                    ha='center', va='center', color='white',
                    fontsize=9, fontweight='bold', clip_on=False)
        
        # --- BOŞ etiketleri: her zaman yaz (küçük dilimde de) ---
        for rect, p, n, left in zip(b2, bos, b_s, dolu):
            pct = int(round(p))
            if pct == 0 or n == 0:
                continue  # 0% (veya 0 kişi) etiketini yazma
            y = rect.get_y() + rect.get_height() / 2
            x = left + max(p, 3) / 2.0
            ax.text(x, y, f"{pct}%\n({int(n)})",
                    ha='center', va='center', color='black',
                    fontsize=9, fontweight='bold', clip_on=False)
        
        ax.set_xlim(0, 100)
        ax.set_xlabel("Oran (%)", fontweight='bold', fontsize=12)
        ax.set_yticklabels(ax.get_yticklabels(), fontweight='bold', fontsize=11)
        
        title = f"Kontenjan Doluluk Durumu – {year}"
        if kontenjan_turu:
            title += f" – {kontenjan_turu}"
        ax.set_title(title, fontsize=14, fontweight='bold', pad=12, color="#2c3e50")
        
        ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.05), ncol=2, frameon=True, fontsize=11)
        ax.grid(axis='x', linestyle='--', alpha=0.25)
        
        plt.tight_layout()
        
        buf = io.BytesIO()
        fig.savefig(buf, format='png', dpi=300, bbox_inches='tight', facecolor='white')
        buf.seek(0)
        out_imgs.append("data:image/png;base64," + base64.b64encode(buf.read()).decode())
        plt.close(fig)
    
    return out_imgs






######################################################################################################################################################################################################################################


def create_kontenjan_charts(df, years, kampus):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import unicodedata
    import textwrap
    
    charts = []
    df = df.copy()
    
    if 'okulBirinci' in df.columns:
        df = df[(df['okulBirinci'] == 0) | (df['okulBirinci'].isna())].copy()
    
    if 'yerlesmeTuru' in df.columns:
        df = df[(df['yerlesmeTuru'] == 'Genel') | (df['yerlesmeTuru'].isna())].copy()
    
    # ANKARA İÇİN: KKTC kayıtlarını filtrele
    if kampus == 'ankara':
        if 'kontenjan' in df.columns:
            df = df[(df['kontenjan'] == 'Genel') | (df['kontenjan'].isna())].copy()
        
        def norm_text(s):
            t = s.astype(str).str.upper().apply(lambda x: unicodedata.normalize('NFKD', x))
            tr = str.maketrans("ÇĞİÖŞÜÂÊÎÔÛİ", "CGIOSUAEIOUI")
            t = t.str.translate(tr)
            t = t.str.replace(r'[^A-Z0-9]+', '', regex=True)
            return t
        
        if 'programAdi' in df.columns:
            prog_norm = norm_text(df['programAdi'])
            kktc_mask = prog_norm.str.contains('KKTC', na=False)
            df = df[~kktc_mask].copy()
        
        if 'fakulteAdi' in df.columns:
            fak_norm = norm_text(df['fakulteAdi'])
            kktc_mask = fak_norm.str.contains('KKTC', na=False)
            df = df[~kktc_mask].copy()
    
    if 'programAdi' in df.columns:
        df['programAdi'] = df['programAdi'].str.replace(r'\(İNGİLİZCE\)', '', regex=True)
        df['programAdi'] = df['programAdi'].str.replace(r'\(INGILIZCE\)', '', regex=True)
        df['programAdi'] = df['programAdi'].str.strip()
    
    if 'fakulteAdi' in df.columns:
        df['fakulteAdi'] = df['fakulteAdi'].str.replace(r'\(İNGİLİZCE\)', '', regex=True)
        df['fakulteAdi'] = df['fakulteAdi'].str.replace(r'\(INGILIZCE\)', '', regex=True)
        df['fakulteAdi'] = df['fakulteAdi'].str.strip()
    
    # Text wrap fonksiyonu
    def wrap_text(text, width=25):
        return '\n'.join(textwrap.wrap(text, width))
    
    # ANKARA: Fakülte bazlı grafik
    if kampus == 'ankara':
        fak_kont = df.groupby(['yil', 'fakulteAdi']).size().reset_index(name='kontenjan')
        pivot = fak_kont.pivot_table(index='fakulteAdi', columns='yil', values='kontenjan', fill_value=0)
        sorted_years = sorted(years)
        
        for i in range(1, len(sorted_years)):
            prev_year = sorted_years[i-1]
            curr_year = sorted_years[i]
            if prev_year in pivot.columns and curr_year in pivot.columns:
                col_name = f"{curr_year} Değişim"
                pivot[col_name] = ((pivot[curr_year] - pivot[prev_year]) / pivot[prev_year] * 100).fillna(0)
        
        last_year = max(years)
        if last_year in pivot.columns:
            pivot = pivot.sort_values(by=last_year, ascending=False)
        
        fig, ax = plt.subplots(figsize=(14, 12), dpi=1000)
        bar_height = 0.5
        spacing = 1.8
        idx = np.arange(len(pivot)) * spacing
        color_list = ['#5DADE2', '#2874A6', '#1B4F72', '#145A8C', '#0E3A5C']
        colors = {sorted_years[i]: color_list[i % len(color_list)] for i in range(len(sorted_years))}
        bars_list = []
        
        for i, year in enumerate(sorted_years):
            if year in pivot.columns:
                offset = (i - len(sorted_years)/2 + 0.5) * bar_height
                bars = ax.barh(idx + offset, pivot[year], bar_height, label=str(year), color=colors.get(year, '#333'))
                bars_list.append((bars, year))
        
        xmax = pivot[[y for y in sorted_years if y in pivot.columns]].max().max()
        ax.set_xlim(0, xmax * 1.25 + 20)  # MARGİN ARTTIRILDI (10'dan 1.25*xmax + 20'ye)
        
        def add_labels(ax, bars, year, values):
            degisim_col = f"{year} Değişim"
            has_degisim = degisim_col in pivot.columns
            for bar, val in zip(bars, values):
                x = bar.get_width()
                y = bar.get_y() + bar.get_height()/2
                if has_degisim:
                    idx_val = list(values).index(val)
                    ch = pivot[degisim_col].iloc[idx_val]
                    if abs(ch) > 0.01:
                        txt = f"{int(val)} ({ch:+.1f}%)"
                        color = "green" if ch > 0 else ("red" if ch < 0 else "black")
                    else:
                        txt = f"{int(val)}"
                        color = "black"
                else:
                    txt = f"{int(val)}"
                    color = "black"
                ax.text(x + xmax*0.02, y, txt, va="center", fontsize=12, color=color, fontweight='bold')
        
        for bars, year in bars_list:
            if year in pivot.columns:
                add_labels(ax, bars, year, pivot[year])
        
        # Wrap edilen etiketler
        wrapped_labels = [wrap_text(label) for label in pivot.index]
        ax.set_yticks(idx)
        ax.set_yticklabels(wrapped_labels, fontsize=13)
        ax.set_xlabel("Aday Sayısı", fontsize=14)
        ax.set_title("Fakülte Bazlı Yerleşen Aday Sayısı", fontsize=17, fontweight="bold", color="#2c3e50", pad=20)
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=len(sorted_years), frameon=False, fontsize=12)
        ax.grid(axis="x", linestyle="--", color="grey", alpha=0.3)
        ax.set_facecolor("white")
        ax.invert_yaxis()
        fig.tight_layout()
        
        buf = io.BytesIO()
        fig.savefig(buf, format='png', dpi=1000, bbox_inches='tight', facecolor='white')
        buf.seek(0)
        img_base64 = base64.b64encode(buf.read()).decode()
        plt.close(fig)
        
        img_element = html.Img(src=f'data:image/png;base64,{img_base64}', style={'width': '100%', 'height': 'auto'})
        charts.append(create_chart_container("Fakülte Bazında Kontenjan", img_element))
    
    # KKTC: Kontenjan türüne göre grafik
    elif kampus == 'kktc':
        # ProgramAdi'nden kontenjan türünü çıkar
        df_kktc = df.copy()
        df_kktc['kontenjan_turu'] = df_kktc['programAdi'].str.extract(r'\((BURSLU|ÜCRETLİ|%50 İNDİRİMLİ)\)', expand=False)
        df_kktc['programAdi_temiz'] = df_kktc['programAdi'].str.replace(r'\s*\((BURSLU|ÜCRETLİ|%50 İNDİRİMLİ)\)', '', regex=True)
        df_kktc['programAdi_temiz'] = df_kktc['programAdi_temiz'].str.replace(r'\s*\(UOLP-SUNY NEW PALTZ\)', '', regex=True)
        df_kktc['programAdi_temiz'] = df_kktc['programAdi_temiz'].str.strip()
        
        # Kontenjan türü olmayanları filtrele
        df_kktc = df_kktc[df_kktc['kontenjan_turu'].notna()]
        
        kontenjan_turleri = ['BURSLU', '%50 İNDİRİMLİ', 'ÜCRETLİ']
        
        for kont_turu in kontenjan_turleri:
            kont_df = df_kktc[df_kktc['kontenjan_turu'] == kont_turu]
            if len(kont_df) == 0:
                continue
                
            # Program bazında gruplama
            prog_kont = kont_df.groupby(['yil', 'programAdi_temiz']).size().reset_index(name='adet')
            pivot = prog_kont.pivot_table(index='programAdi_temiz', columns='yil', values='adet', fill_value=0)
            
            if len(pivot) == 0:
                continue
            
            sorted_years = sorted(years)
            
            # Değişim hesapla
            for i in range(1, len(sorted_years)):
                prev_year = sorted_years[i-1]
                curr_year = sorted_years[i]
                if prev_year in pivot.columns and curr_year in pivot.columns:
                    col_name = f"{curr_year} Değişim"
                    pivot[col_name] = pivot.apply(
                        lambda row: ((row[curr_year] - row[prev_year]) / row[prev_year] * 100) if row[prev_year] > 0 else 0,
                        axis=1
                    )
            
            # Son yıla göre sırala - REVERSE
            last_year = max(years)
            if last_year in pivot.columns:
                pivot = pivot.sort_values(by=last_year, ascending=False)
            
            # Programları ikiye böl - YAN YANA GÖSTERİM İÇİN
            num_programs = len(pivot)
            mid_point = (num_programs + 1) // 2
            
            pivot_left = pivot.iloc[:mid_point]
            pivot_right = pivot.iloc[mid_point:]
            
            # Yan yana iki subplot oluştur - ÇOK DAHA BÜYÜK BOYUT
            fig_height = max(20, mid_point * 2.5)
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(30, fig_height), dpi=600)
            
            # Ankara ile aynı renkler
            color_list = ['#5DADE2', '#2874A6', '#1B4F72', '#145A8C', '#0E3A5C']
            colors = {sorted_years[i]: color_list[i % len(color_list)] for i in range(len(sorted_years))}
            
            def plot_side(ax, pivot_part, side_name, is_right=False):
                if len(pivot_part) == 0:
                    ax.axis('off')
                    return
                
                bar_height = 0.8
                spacing = 3.0
                idx = np.arange(len(pivot_part)) * spacing
                bars_list = []
                
                for i, year in enumerate(sorted_years):
                    if year in pivot_part.columns:
                        offset = (i - len(sorted_years)/2 + 0.5) * bar_height
                        bars = ax.barh(idx + offset, pivot_part[year], bar_height, label=str(year), color=colors.get(year, '#333'))
                        bars_list.append((bars, year))
                
                xmax = pivot_part[[y for y in sorted_years if y in pivot_part.columns]].max().max()
                ax.set_xlim(0, xmax + 12)
                
                # Label ekleme fonksiyonu - DEĞİŞİM 0 İSE KIRMIZI
                def add_labels_kktc(ax, bars, year, values, pivot_data):
                    degisim_col = f"{year} Değişim"
                    has_degisim = degisim_col in pivot_data.columns
                    for bar, val in zip(bars, values):
                        x = bar.get_width()
                        y = bar.get_y() + bar.get_height()/2
                        if val == 0:
                            continue
                        if has_degisim:
                            idx_val = list(values).index(val)
                            ch = pivot_data[degisim_col].iloc[idx_val]
                            if abs(ch) > 0.01:
                                txt = f"{int(val)} ({ch:+.1f}%)"
                                color = "green" if ch > 0 else ("red" if ch < 0 else "black")
                            else:
                                # DEĞİŞİM 0 İSE KIRMIZI İLE (+0.0%) YAZ
                                txt = f"{int(val)} (+0.0%)"
                                color = "red"
                        else:
                            txt = f"{int(val)}"
                            color = "black"
                        # BARLAR VE SAYILAR ARASINDAKI UZAKLIK AZALTILDI (1.5'ten 0.8'e)
                        ax.text(x + 0.4, y, txt, va="center", fontsize=18, color=color, fontweight='bold')
                
                for bars, year in bars_list:
                    if year in pivot_part.columns:
                        add_labels_kktc(ax, bars, year, pivot_part[year], pivot_part)
                
                # Wrap edilen etiketler - BÜYÜK FONT
                wrapped_labels = [wrap_text(label) for label in pivot_part.index]
                ax.set_yticks(idx)
                ax.set_yticklabels(wrapped_labels, fontsize=20)
                ax.set_xlabel("Aday Sayısı", fontsize=20)
                
                # Sağ taraftaki grafik için y-axis'i sağa al
                if is_right:
                    ax.yaxis.tick_right()
                    ax.yaxis.set_label_position("right")
                
                ax.grid(axis="x", linestyle="--", color="grey", alpha=0.3)
                ax.set_facecolor("white")
                ax.invert_yaxis()
            
            # Sol taraf
            plot_side(ax1, pivot_left, "Sol", is_right=False)
            
            # Sağ taraf - program adları sağda
            plot_side(ax2, pivot_right, "Sağ", is_right=True)
            
            # Ortak başlık
            fig.suptitle(f"{kont_turu}- Programlar Bazlı Yerleşen Aday Sayısı", 
                        fontsize=24, fontweight="bold", color="#2c3e50", y=0.98)
            
            # Ortak legend
            handles, labels = ax1.get_legend_handles_labels()
            fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, -0.01), ncol=len(sorted_years), frameon=False, fontsize=20)
            
            fig.tight_layout(rect=[0, 0.01, 1, 0.97])
            
            buf = io.BytesIO()
            fig.savefig(buf, format='png', dpi=600, bbox_inches='tight', facecolor='white')
            buf.seek(0)
            img_base64 = base64.b64encode(buf.read()).decode()
            plt.close(fig)
            
            img_element = html.Img(src=f'data:image/png;base64,{img_base64}', style={'width': '100%', 'height': 'auto'})
            charts.append(create_chart_container(f"{kont_turu} Programlar", img_element))
    
    # BÖLÜM BAZINDA GRAFİKLER (Her iki kampüs için)
    if kampus == 'ankara':
        # Ankara: Fakülte bazında bölümleri göster
        for fak in df['fakulteAdi'].unique():
            fak_df = df[df['fakulteAdi'] == fak]
            prog_kont = fak_df.groupby(['yil', 'programAdi']).size().reset_index(name='kontenjan')
            pivot = prog_kont.pivot_table(index='programAdi', columns='yil', values='kontenjan', fill_value=0)
            
            if len(pivot) > 0:
                if years:
                    last_year = max(years)
                    if last_year in pivot.columns:
                        pivot = pivot.sort_values(by=last_year, ascending=True)
                
                fig2 = go.Figure()
                
                color_palette = ['#5DADE2', '#2874A6', '#1B4F72', '#145A8C', '#0E3A5C']
                year_colors = {}
                for idx, year in enumerate(sorted(years)):
                    year_colors[year] = color_palette[idx % len(color_palette)]
                
                for year in sorted(years):
                    if year in pivot.columns:
                        fig2.add_trace(go.Bar(name=str(year), y=pivot.index, x=pivot[year], 
                                             orientation='h', marker_color=year_colors.get(year, '#333'), 
                                             text=pivot[year], textposition='outside'))
                
                # BAR KALINLIĞI VE BOŞLUKLAR ARTTIRILDI
                fig2.update_layout(
                    barmode='group',
                    height=max(600, len(pivot)*80),
                    plot_bgcolor='white',
                    margin=dict(l=250),
                    bargap=0.3,
                    bargroupgap=0.15
                )
                charts.append(create_chart_container(f"{fak}", fig2))
    
    return charts
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import unicodedata
    import textwrap
    
    charts = []
    df = df.copy()
    
    if 'okulBirinci' in df.columns:
        df = df[(df['okulBirinci'] == 0) | (df['okulBirinci'].isna())].copy()
    
    if 'yerlesmeTuru' in df.columns:
        df = df[(df['yerlesmeTuru'] == 'Genel') | (df['yerlesmeTuru'].isna())].copy()
    
    # ANKARA İÇİN: KKTC kayıtlarını filtrele
    if kampus == 'ankara':
        if 'kontenjan' in df.columns:
            df = df[(df['kontenjan'] == 'Genel') | (df['kontenjan'].isna())].copy()
        
        def norm_text(s):
            t = s.astype(str).str.upper().apply(lambda x: unicodedata.normalize('NFKD', x))
            tr = str.maketrans("ÇĞİÖŞÜÂÊÎÔÛİ", "CGIOSUAEIOUI")
            t = t.str.translate(tr)
            t = t.str.replace(r'[^A-Z0-9]+', '', regex=True)
            return t
        
        if 'programAdi' in df.columns:
            prog_norm = norm_text(df['programAdi'])
            kktc_mask = prog_norm.str.contains('KKTC', na=False)
            df = df[~kktc_mask].copy()
        
        if 'fakulteAdi' in df.columns:
            fak_norm = norm_text(df['fakulteAdi'])
            kktc_mask = fak_norm.str.contains('KKTC', na=False)
            df = df[~kktc_mask].copy()
    
    if 'programAdi' in df.columns:
        df['programAdi'] = df['programAdi'].str.replace(r'\(İNGİLİZCE\)', '', regex=True)
        df['programAdi'] = df['programAdi'].str.replace(r'\(INGILIZCE\)', '', regex=True)
        df['programAdi'] = df['programAdi'].str.strip()
    
    if 'fakulteAdi' in df.columns:
        df['fakulteAdi'] = df['fakulteAdi'].str.replace(r'\(İNGİLİZCE\)', '', regex=True)
        df['fakulteAdi'] = df['fakulteAdi'].str.replace(r'\(INGILIZCE\)', '', regex=True)
        df['fakulteAdi'] = df['fakulteAdi'].str.strip()
    
    # Text wrap fonksiyonu
    def wrap_text(text, width=25):
        return '\n'.join(textwrap.wrap(text, width))
    
    # ANKARA: Fakülte bazlı grafik
    if kampus == 'ankara':
        fak_kont = df.groupby(['yil', 'fakulteAdi']).size().reset_index(name='kontenjan')
        pivot = fak_kont.pivot_table(index='fakulteAdi', columns='yil', values='kontenjan', fill_value=0)
        sorted_years = sorted(years)
        
        for i in range(1, len(sorted_years)):
            prev_year = sorted_years[i-1]
            curr_year = sorted_years[i]
            if prev_year in pivot.columns and curr_year in pivot.columns:
                col_name = f"{curr_year} Değişim"
                pivot[col_name] = ((pivot[curr_year] - pivot[prev_year]) / pivot[prev_year] * 100).fillna(0)
        
        last_year = max(years)
        if last_year in pivot.columns:
            pivot = pivot.sort_values(by=last_year, ascending=False)
        
        fig, ax = plt.subplots(figsize=(14, 12), dpi=1000)
        bar_height = 0.5
        spacing = 1.8
        idx = np.arange(len(pivot)) * spacing
        color_list = ['#5DADE2', '#2874A6', '#1B4F72', '#145A8C', '#0E3A5C']
        colors = {sorted_years[i]: color_list[i % len(color_list)] for i in range(len(sorted_years))}
        bars_list = []
        
        for i, year in enumerate(sorted_years):
            if year in pivot.columns:
                offset = (i - len(sorted_years)/2 + 0.5) * bar_height
                bars = ax.barh(idx + offset, pivot[year], bar_height, label=str(year), color=colors.get(year, '#333'))
                bars_list.append((bars, year))
        
        xmax = pivot[[y for y in sorted_years if y in pivot.columns]].max().max()
        ax.set_xlim(0, xmax + 10)
        
        def add_labels(ax, bars, year, values):
            degisim_col = f"{year} Değişim"
            has_degisim = degisim_col in pivot.columns
            for bar, val in zip(bars, values):
                x = bar.get_width()
                y = bar.get_y() + bar.get_height()/2
                if has_degisim:
                    idx_val = list(values).index(val)
                    ch = pivot[degisim_col].iloc[idx_val]
                    if abs(ch) > 0.01:
                        txt = f"{int(val)} ({ch:+.1f}%)"
                        color = "green" if ch > 0 else ("red" if ch < 0 else "black")
                    else:
                        txt = f"{int(val)}"
                        color = "black"
                else:
                    txt = f"{int(val)}"
                    color = "black"
                ax.text(x + 2, y, txt, va="center", fontsize=12, color=color, fontweight='bold')
        
        for bars, year in bars_list:
            if year in pivot.columns:
                add_labels(ax, bars, year, pivot[year])
        
        # Wrap edilen etiketler
        wrapped_labels = [wrap_text(label) for label in pivot.index]
        ax.set_yticks(idx)
        ax.set_yticklabels(wrapped_labels, fontsize=13)
        ax.set_xlabel("Aday Sayısı", fontsize=14)
        ax.set_title("Fakülte Bazlı Yerleşen Aday Sayısı", fontsize=17, fontweight="bold", color="#2c3e50", pad=20)
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=len(sorted_years), frameon=False, fontsize=12)
        ax.grid(axis="x", linestyle="--", color="grey", alpha=0.3)
        ax.set_facecolor("white")
        ax.invert_yaxis()
        fig.tight_layout()
        
        buf = io.BytesIO()
        fig.savefig(buf, format='png', dpi=1000, bbox_inches='tight', facecolor='white')
        buf.seek(0)
        img_base64 = base64.b64encode(buf.read()).decode()
        plt.close(fig)
        
        img_element = html.Img(src=f'data:image/png;base64,{img_base64}', style={'width': '100%', 'height': 'auto'})
        charts.append(create_chart_container("Fakülte Bazında Kontenjan", img_element))
    
    # KKTC: Kontenjan türüne göre grafik
    elif kampus == 'kktc':
        # ProgramAdi'nden kontenjan türünü çıkar
        df_kktc = df.copy()
        df_kktc['kontenjan_turu'] = df_kktc['programAdi'].str.extract(r'\((BURSLU|ÜCRETLİ|%50 İNDİRİMLİ)\)', expand=False)
        df_kktc['programAdi_temiz'] = df_kktc['programAdi'].str.replace(r'\s*\((BURSLU|ÜCRETLİ|%50 İNDİRİMLİ)\)', '', regex=True)
        df_kktc['programAdi_temiz'] = df_kktc['programAdi_temiz'].str.replace(r'\s*\(UOLP-SUNY NEW PALTZ\)', '', regex=True)
        df_kktc['programAdi_temiz'] = df_kktc['programAdi_temiz'].str.strip()
        
        # Kontenjan türü olmayanları filtrele
        df_kktc = df_kktc[df_kktc['kontenjan_turu'].notna()]
        
        kontenjan_turleri = ['BURSLU', '%50 İNDİRİMLİ', 'ÜCRETLİ']
        
        for kont_turu in kontenjan_turleri:
            kont_df = df_kktc[df_kktc['kontenjan_turu'] == kont_turu]
            if len(kont_df) == 0:
                continue
                
            # Program bazında gruplama
            prog_kont = kont_df.groupby(['yil', 'programAdi_temiz']).size().reset_index(name='adet')
            pivot = prog_kont.pivot_table(index='programAdi_temiz', columns='yil', values='adet', fill_value=0)
            
            if len(pivot) == 0:
                continue
            
            sorted_years = sorted(years)
            
            # Değişim hesapla
            for i in range(1, len(sorted_years)):
                prev_year = sorted_years[i-1]
                curr_year = sorted_years[i]
                if prev_year in pivot.columns and curr_year in pivot.columns:
                    col_name = f"{curr_year} Değişim"
                    pivot[col_name] = pivot.apply(
                        lambda row: ((row[curr_year] - row[prev_year]) / row[prev_year] * 100) if row[prev_year] > 0 else 0,
                        axis=1
                    )
            
            # Son yıla göre sırala - REVERSE
            last_year = max(years)
            if last_year in pivot.columns:
                pivot = pivot.sort_values(by=last_year, ascending=False)
            
            # Programları ikiye böl - YAN YANA GÖSTERİM İÇİN
            num_programs = len(pivot)
            mid_point = (num_programs + 1) // 2
            
            pivot_left = pivot.iloc[:mid_point]
            pivot_right = pivot.iloc[mid_point:]
            
            # Yan yana iki subplot oluştur - ÇOK DAHA BÜYÜK BOYUT
            fig_height = max(20, mid_point * 2.5)
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(30, fig_height), dpi=1000)
            
            # Ankara ile aynı renkler
            color_list = ['#5DADE2', '#2874A6', '#1B4F72', '#145A8C', '#0E3A5C']
            colors = {sorted_years[i]: color_list[i % len(color_list)] for i in range(len(sorted_years))}
            
            def plot_side(ax, pivot_part, side_name, is_right=False):
                if len(pivot_part) == 0:
                    ax.axis('off')
                    return
                
                bar_height = 0.8
                spacing = 3.0
                idx = np.arange(len(pivot_part)) * spacing
                bars_list = []
                
                for i, year in enumerate(sorted_years):
                    if year in pivot_part.columns:
                        offset = (i - len(sorted_years)/2 + 0.5) * bar_height
                        bars = ax.barh(idx + offset, pivot_part[year], bar_height, label=str(year), color=colors.get(year, '#333'))
                        bars_list.append((bars, year))
                
                xmax = pivot_part[[y for y in sorted_years if y in pivot_part.columns]].max().max()
                ax.set_xlim(0, xmax + 10)
                
                # Label ekleme fonksiyonu - BÜYÜK FONT
                def add_labels_kktc(ax, bars, year, values, pivot_data):
                    degisim_col = f"{year} Değişim"
                    has_degisim = degisim_col in pivot_data.columns
                    for bar, val in zip(bars, values):
                        x = bar.get_width()
                        y = bar.get_y() + bar.get_height()/2
                        if val == 0:
                            continue
                        if has_degisim:
                            idx_val = list(values).index(val)
                            ch = pivot_data[degisim_col].iloc[idx_val]
                            if abs(ch) > 0.01:
                                txt = f"{int(val)} ({ch:+.1f}%)"
                                color = "green" if ch > 0 else ("red" if ch < 0 else "black")
                            else:
                                txt = f"{int(val)}"
                                color = "black"
                        else:
                            txt = f"{int(val)}"
                            color = "black"
                        ax.text(x + 1.5, y, txt, va="center", fontsize=15, color=color, fontweight='bold')
                
                for bars, year in bars_list:
                    if year in pivot_part.columns:
                        add_labels_kktc(ax, bars, year, pivot_part[year], pivot_part)
                
                # Wrap edilen etiketler - BÜYÜK FONT
                wrapped_labels = [wrap_text(label) for label in pivot_part.index]
                ax.set_yticks(idx)
                ax.set_yticklabels(wrapped_labels, fontsize=16)
                ax.set_xlabel("Aday Sayısı", fontsize=16)
                
                # Sağ taraftaki grafik için y-axis'i sağa al
                if is_right:
                    ax.yaxis.tick_right()
                    ax.yaxis.set_label_position("right")
                
                ax.grid(axis="x", linestyle="--", color="grey", alpha=0.3)
                ax.set_facecolor("white")
                ax.invert_yaxis()
            
            # Sol taraf
            plot_side(ax1, pivot_left, "Sol", is_right=False)
            
            # Sağ taraf - program adları sağda
            plot_side(ax2, pivot_right, "Sağ", is_right=True)
            
            # Ortak başlık
            fig.suptitle(f"ODTÜ Kuzey Kıbrıs Kampüsü - {kont_turu} Programlar Bazlı Yerleşen Aday Sayısı (2023-2025)", 
                        fontsize=18, fontweight="bold", color="#2c3e50", y=0.98)
            
            # Ortak legend
            handles, labels = ax1.get_legend_handles_labels()
            fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, -0.01), ncol=len(sorted_years), frameon=False, fontsize=13)
            
            fig.tight_layout(rect=[0, 0.01, 1, 0.97])
            
            buf = io.BytesIO()
            fig.savefig(buf, format='png', dpi=1000, bbox_inches='tight', facecolor='white')
            buf.seek(0)
            img_base64 = base64.b64encode(buf.read()).decode()
            plt.close(fig)
            
            img_element = html.Img(src=f'data:image/png;base64,{img_base64}', style={'width': '100%', 'height': 'auto'})
            charts.append(create_chart_container(f"{kont_turu} Programlar", img_element))
    
    # BÖLÜM BAZINDA GRAFİKLER (Her iki kampüs için)
    if kampus == 'ankara':
        # Ankara: Fakülte bazında bölümleri göster
        for fak in df['fakulteAdi'].unique():
            fak_df = df[df['fakulteAdi'] == fak]
            prog_kont = fak_df.groupby(['yil', 'programAdi']).size().reset_index(name='kontenjan')
            pivot = prog_kont.pivot_table(index='programAdi', columns='yil', values='kontenjan', fill_value=0)
            
            if len(pivot) > 0:
                if years:
                    last_year = max(years)
                    if last_year in pivot.columns:
                        pivot = pivot.sort_values(by=last_year, ascending=True)
                
                fig2 = go.Figure()
                
                color_palette = ['#5DADE2', '#2874A6', '#1B4F72', '#145A8C', '#0E3A5C']
                year_colors = {}
                for idx, year in enumerate(sorted(years)):
                    year_colors[year] = color_palette[idx % len(color_palette)]
                
                for year in sorted(years):
                    if year in pivot.columns:
                        fig2.add_trace(go.Bar(name=str(year), y=pivot.index, x=pivot[year], 
                                             orientation='h', marker_color=year_colors.get(year, '#333'), 
                                             text=pivot[year], textposition='outside'))
                
                # BAR KALINLIĞI VE BOŞLUKLAR ARTTIRILDI
                fig2.update_layout(
                    barmode='group',
                    height=max(600, len(pivot)*70),  # 40'tan 70'e - barlar kalınlaştı
                    plot_bgcolor='white',
                    margin=dict(l=250),
                    bargap=0.3,  # Programlar arası boşluk (0-1 arası, default 0.2)
                    bargroupgap=0.15  # Grup içi barlar arası boşluk (default 0)
                )
                charts.append(create_chart_container(f"{fak}", fig2))
    
    return charts











######################################################################################################################################################################################################################################

def create_trend_charts(df, years, kampus):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd
    import io, base64, unicodedata
    from dash import html
    from matplotlib.lines import Line2D
    charts = []
    if years is None or len(years) < 2:
        return [html.Div("❗ Trend analizi için en az 2 yıl verisi gerekli",
                         style={'textAlign': 'center', 'padding': '100px',
                                'color': '#94a3b8', 'fontSize': '18px'})]
    df = df.copy()
    
    if 'okulBirinci' in df.columns:
        df = df[(df['okulBirinci'] == 0) | (df['okulBirinci'].isna())].copy()
    if 'yerlesmeTuru' in df.columns:
        df = df[(df['yerlesmeTuru'] == 'Genel') | (df['yerlesmeTuru'].isna())].copy()
    
    # ANKARA İÇİN: KKTC kayıtlarını filtrele
    if kampus == 'ankara':
        if 'kontenjan' in df.columns:
            df = df[(df['kontenjan'] == 'Genel') | (df['kontenjan'].isna())].copy()
        
        def norm_text(s):
            t = s.astype(str).str.upper().apply(lambda x: unicodedata.normalize('NFKD', x))
            tr = str.maketrans("ÇĞİÖŞÜÂÊÎÔÛİ", "CGIOSUAEIOUI")
            t = t.str.translate(tr)
            t = t.str.replace(r'[^A-Z0-9]+', '', regex=True)
            return t
        
        if 'programAdi' in df.columns:
            prog_norm = norm_text(df['programAdi'])
            kktc_mask = prog_norm.str.contains('KKTC', na=False)
            df = df[~kktc_mask].copy()
        
        if 'fakulteAdi' in df.columns:
            fak_norm = norm_text(df['fakulteAdi'])
            kktc_mask = fak_norm.str.contains('KKTC', na=False)
            df = df[~kktc_mask].copy()
    
    df['yil'] = df['yil'].astype(str)
    sorted_years = [str(y) for y in sorted({int(str(y)) for y in years})]
    last_year = sorted_years[-1]
    
    # ANKARA: Fakülte bazında trend
    if kampus == 'ankara':
        fakulteler = sorted(df['fakulteAdi'].dropna().unique())
        
        for fakulte in fakulteler:
            fakulte_df = df[df['fakulteAdi'] == fakulte].copy()
            puan_turleri_tum = ['SAY', 'SÖZ', 'EA']
            puan_adlari_tum  = ['Sayısal', 'Sözel', 'Eşit Ağırlık']
            title_colors     = {'SAY':'#e74c3c', 'SÖZ':'#3498db', 'EA':'#f39c12'}
            valid_panels = []
            
            for pt, padi in zip(puan_turleri_tum, puan_adlari_tum):
                sub = fakulte_df[fakulte_df['yerlestigiPuanTuru'] == pt]
                if sub.empty:
                    continue
                pv = sub.pivot_table(index='programAdi', columns='yil',
                                     values='yerKullanilanBasariSirasi', aggfunc='max')
                pv = pv.reindex(columns=sorted_years)
                if not pv.dropna(thresh=2).empty:
                    valid_panels.append((pt, padi))
            
            if not valid_panels:
                continue
            
            n_panels = len(valid_panels)
            if n_panels == 1:
                fig, axes = plt.subplots(1, 1, figsize=(8, 10), dpi=300)
                axes = [axes]
            else:
                fig, axes = plt.subplots(1, n_panels, figsize=(7*n_panels, 10), dpi=300)
            
            for idx, (pt, padi) in enumerate(valid_panels):
                ax = axes[idx]
                sub = fakulte_df[fakulte_df['yerlestigiPuanTuru'] == pt]
                pv = sub.pivot_table(index='programAdi', columns='yil',
                                     values='yerKullanilanBasariSirasi', aggfunc='max')
                pv = pv.reindex(columns=sorted_years)
                valid = pv.dropna(thresh=2)
                
                if last_year in valid.columns:
                    valid = valid.sort_values(by=last_year, ascending=True)
                
                def wrap_text(text, max_chars=20):
                    t = (text or '').replace('(İNGİLİZCE)', '').strip()
                    if len(t) <= max_chars:
                        return t
                    words, lines, cur, clen = t.split(), [], [], 0
                    for w in words:
                        add = len(w) + (1 if cur else 0)
                        if clen + add <= max_chars:
                            cur.append(w); clen += add
                        else:
                            lines.append(' '.join(cur)); cur, clen = [w], len(w)
                    if cur: lines.append(' '.join(cur))
                    return '\n'.join(lines)
                
                program_names = [wrap_text(n) for n in valid.index]
                n_prog = len(program_names)
                y_base = (n_prog - 1 - np.arange(n_prog)) * 3.0
                
                vals = [float(v) for v in valid.values.flatten() if pd.notna(v)]
                if vals:
                    rmin, rmax = min(vals), max(vals)
                    rrange = (rmax - rmin) if rmax != rmin else 1.0
                else:
                    rmin, rrange = 0.0, 1.0
                
                label_positions = []
                for i, (_, row) in enumerate(valid.iterrows()):
                    xs, ys, ranks = [], [], []
                    for j, y in enumerate(sorted_years):
                        if y in valid.columns and not pd.isna(row[y]):
                            r = float(row[y])
                            ranks.append(r); xs.append(j)
                            frac = (r - rmin) / rrange
                            ys.append(y_base[i] + frac * 2.0)
                    
                    if len(ranks) >= 2:
                        trend = ranks[-1] - ranks[0]
                        color = '#27ae60' if trend < 0 else ('#e74c3c' if trend > 0 else '#95a5a6')
                        ax.plot(xs, ys, 'o-', lw=4, ms=8, color=color, alpha=0.85)
                        
                        for xk, yk, rk in zip(xs, ys, ranks):
                            ax.annotate(f'{int(rk):,}', (xk, yk), xytext=(0, 15),
                                        textcoords="offset points", ha='center', va='bottom',
                                        fontsize=9, fontweight='bold',
                                        bbox=dict(boxstyle="round,pad=0.2", facecolor='white',
                                                  edgecolor=color, alpha=0.9))
                    
                    label_positions.append(np.mean(ys) if ys else y_base[i] + 1.0)
                
                ax.set_yticks(label_positions)
                ax.set_yticklabels(program_names, fontsize=10)
                ax.set_ylim(-1, (max(y_base) + 3.0) if len(y_base) > 0 else 3.0)
                ax.set_xticks(range(len(sorted_years)))
                ax.set_xticklabels(sorted_years, fontsize=12, fontweight='bold')
                ax.set_xlim(-0.3, len(sorted_years) - 0.7)
                ax.grid(True, axis='x', alpha=0.3, linestyle='--')
                ax.grid(True, axis='y', color='lightgrey', alpha=0.5, linestyle='--')
                ax.set_title(f'{padi} ({pt})', fontsize=14, fontweight='bold',
                             color={'SAY':'#e74c3c','SÖZ':'#3498db','EA':'#f39c12'}.get(pt, '#2c3e50'),
                             pad=15)
                
                if idx == 0:
                    ax.set_xlabel('Yıl', fontsize=12, fontweight='bold')
                    ax.set_ylabel('Bölümler', fontsize=12, fontweight='bold')
            
            legend_elements = [
                Line2D([0], [0], color='#27ae60', lw=6, label='Sıralama Azaldı (↓)'),
                Line2D([0], [0], color='#e74c3c',  lw=6, label='Sıralama Arttı (↑)')
            ]
            fig.legend(handles=legend_elements, loc='lower center', bbox_to_anchor=(0.5, 0.02),
                       ncol=3, fontsize=12, frameon=True, fancybox=True, shadow=True,
                       handlelength=2.6, handletextpad=0.8)
            
            plt.tight_layout()
            plt.subplots_adjust(bottom=0.12)
            
            buf = io.BytesIO()
            fig.savefig(buf, format='png', dpi=300, bbox_inches='tight', facecolor='white')
            buf.seek(0)
            img_base64 = base64.b64encode(buf.read()).decode()
            plt.close(fig)
            
            img_element = html.Img(src=f'data:image/png;base64,{img_base64}',
                                   style={'width': '100%', 'height': 'auto'})
            charts.append(create_chart_container(f"{fakulte} - Taban Sıralama Trendi", img_element))
    
    # KKTC: Kontenjan türüne göre trend (programAdi'nden kontenjan türünü extract et)
    elif kampus == 'kktc':
        # ProgramAdi'nden kontenjan türünü çıkar
        df_kktc = df.copy()
        df_kktc['kontenjan_turu'] = df_kktc['programAdi'].str.extract(r'\((BURSLU|ÜCRETLİ|%50 İNDİRİMLİ)\)', expand=False)
        df_kktc['programAdi_temiz'] = df_kktc['programAdi'].str.replace(r'\s*\((BURSLU|ÜCRETLİ|%50 İNDİRİMLİ)\)', '', regex=True).str.strip()
        
        # Kontenjan türü olmayanları filtrele
        df_kktc = df_kktc[df_kktc['kontenjan_turu'].notna()]
        
        kontenjan_turleri = ['BURSLU', '%50 İNDİRİMLİ', 'ÜCRETLİ']
        
        for kont_turu in kontenjan_turleri:
            kont_df = df_kktc[df_kktc['kontenjan_turu'] == kont_turu].copy()
            
            if len(kont_df) == 0:
                continue
            
            # Tüm bölümleri al
            pv = kont_df.pivot_table(index='programAdi_temiz', columns='yil',
                                     values='yerKullanilanBasariSirasi', aggfunc='max')
            pv = pv.reindex(columns=sorted_years)
            valid = pv.dropna(thresh=2)
            
            if len(valid) == 0:
                continue
            
            if last_year in valid.columns:
                valid = valid.sort_values(by=last_year, ascending=True)
            
            # 2 panele böl
            n_prog = len(valid)
            mid = n_prog // 2
            
            fig, axes = plt.subplots(1, 2, figsize=(14, 10), dpi=300)
            
            for panel_idx, (start, end) in enumerate([(0, mid), (mid, n_prog)]):
                ax = axes[panel_idx]
                panel_data = valid.iloc[start:end]
                
                if len(panel_data) == 0:
                    ax.axis('off')
                    continue
                
                def wrap_text(text, max_chars=25):
                    t = (text or '').strip()
                    if len(t) <= max_chars:
                        return t
                    words, lines, cur, clen = t.split(), [], [], 0
                    for w in words:
                        add = len(w) + (1 if cur else 0)
                        if clen + add <= max_chars:
                            cur.append(w); clen += add
                        else:
                            lines.append(' '.join(cur)); cur, clen = [w], len(w)
                    if cur: lines.append(' '.join(cur))
                    return '\n'.join(lines)
                
                program_names = [wrap_text(n) for n in panel_data.index]
                n_prog_panel = len(program_names)
                y_base = (n_prog_panel - 1 - np.arange(n_prog_panel)) * 3.0
                
                vals = [float(v) for v in panel_data.values.flatten() if pd.notna(v)]
                if vals:
                    rmin, rmax = min(vals), max(vals)
                    rrange = (rmax - rmin) if rmax != rmin else 1.0
                else:
                    rmin, rrange = 0.0, 1.0
                
                label_positions = []
                for i, (_, row) in enumerate(panel_data.iterrows()):
                    xs, ys, ranks = [], [], []
                    for j, y in enumerate(sorted_years):
                        if y in panel_data.columns and not pd.isna(row[y]):
                            r = float(row[y])
                            ranks.append(r); xs.append(j)
                            frac = (r - rmin) / rrange
                            ys.append(y_base[i] + frac * 2.0)
                    
                    if len(ranks) >= 2:
                        trend = ranks[-1] - ranks[0]
                        color = '#27ae60' if trend < 0 else ('#e74c3c' if trend > 0 else '#95a5a6')
                        ax.plot(xs, ys, 'o-', lw=4, ms=8, color=color, alpha=0.85)
                        
                        for xk, yk, rk in zip(xs, ys, ranks):
                            ax.annotate(f'{int(rk):,}', (xk, yk), xytext=(0, 15),
                                        textcoords="offset points", ha='center', va='bottom',
                                        fontsize=9, fontweight='bold',
                                        bbox=dict(boxstyle="round,pad=0.2", facecolor='white',
                                                  edgecolor=color, alpha=0.9))
                    
                    label_positions.append(np.mean(ys) if ys else y_base[i] + 1.0)
                
                ax.set_yticks(label_positions)
                ax.set_yticklabels(program_names, fontsize=10)
                ax.set_ylim(-1, (max(y_base) + 3.0) if len(y_base) > 0 else 3.0)
                ax.set_xticks(range(len(sorted_years)))
                ax.set_xticklabels(sorted_years, fontsize=12, fontweight='bold')
                ax.set_xlim(-0.3, len(sorted_years) - 0.7)
                ax.grid(True, axis='x', alpha=0.3, linestyle='--')
                ax.grid(True, axis='y', color='lightgrey', alpha=0.5, linestyle='--')
                
                if panel_idx == 0:
                    ax.set_ylabel('Bölümler', fontsize=12, fontweight='bold')
            
            legend_elements = [
                Line2D([0], [0], color='#27ae60', lw=6, label='Sıralama Azaldı (↓)'),
                Line2D([0], [0], color='#e74c3c',  lw=6, label='Sıralama Arttı (↑)')
            ]
            fig.legend(handles=legend_elements, loc='lower center', bbox_to_anchor=(0.5, 0.02),
                       ncol=2, fontsize=12, frameon=True, fancybox=True, shadow=True,
                       handlelength=2.6, handletextpad=0.8)
            
            plt.tight_layout()
            plt.subplots_adjust(bottom=0.10)
            
            buf = io.BytesIO()
            fig.savefig(buf, format='png', dpi=300, bbox_inches='tight', facecolor='white')
            buf.seek(0)
            img_base64 = base64.b64encode(buf.read()).decode()
            plt.close(fig)
            
            img_element = html.Img(src=f'data:image/png;base64,{img_base64}',
                                   style={'width': '100%', 'height': 'auto'})
            charts.append(create_chart_container(f"{kont_turu} Programların Yıllara Göre Taban Sıralaması", img_element))
    
    if not charts:
        return [html.Div("Grafik oluşturulamadı",
                         style={'textAlign': 'center', 'padding': '100px',
                                'color': '#94a3b8', 'fontSize': '18px'})]
    return charts

######################################################################################################################################################################################################################################


def create_top_analysis(df, years, kampus):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from textwrap import fill
    import matplotlib.patheffects as pe
    charts = []
    
    if 'programAdi' in df.columns:
        df['programAdi'] = df['programAdi'].str.replace(r'\(İNGİLİZCE\)', '', regex=True)
        df['programAdi'] = df['programAdi'].str.replace(r'\(INGILIZCE\)', '', regex=True)
        df['programAdi'] = df['programAdi'].str.strip()
        
    if 'yerKullanilanBasariSirasi' not in df.columns:
        return [html.Div("Sıralama verisi bulunamadı", style={'textAlign': 'center', 'padding': '100px', 'color': '#94a3b8', 'fontSize': '18px'})]
    
    sorted_years = sorted(years)
    vertical_lines = []
    for i in range(len(sorted_years) - 1):
        vertical_lines.append(dict(type='line', x0=i + 0.5, x1=i + 0.5, y0=0, y1=1, yref='paper', line=dict(color='lightgray', width=2, dash='dash')))
    
    # ANKARA: İlk 100 ve İlk 1000 analizi
    if kampus == 'ankara':
        df_top100 = df[df['yerKullanilanBasariSirasi'] <= 100].copy()
        df_top1000 = df[df['yerKullanilanBasariSirasi'] <= 1000].copy()
        
        # İlk 100 - Puan Türü Dağılımı
        if len(df_top100) > 0:
            top100_puan = df_top100.groupby(['yil', 'yerlestigiPuanTuru']).size().reset_index(name='count')
            top100_puan['yil'] = top100_puan['yil'].astype(str)
            fig1 = go.Figure()
            colors_puan = {'SAY': '#5DADE2', 'EA': '#52BE80', 'SÖZ': '#EC7063', 'DİL': '#F4D03F'}
            for puan_turu in ['SAY', 'EA', 'SÖZ', 'DİL']:
                data = top100_puan[top100_puan['yerlestigiPuanTuru'] == puan_turu]
                if len(data) > 0:
                    fig1.add_trace(go.Bar(x=data['yil'], y=data['count'], name=puan_turu, marker_color=colors_puan.get(puan_turu, '#999'), text=data['count'], textposition='outside', textfont=dict(size=12, color='black', family='Arial Black'), hovertemplate=f'<b>{puan_turu}</b><br>Yıl: %{{x}}<br>Aday: %{{y}}<extra></extra>'))
            fig1.update_layout(title='İlk 100 Adayın Puan Türü Dağılımı', xaxis_title='', yaxis_title='Kişi', plot_bgcolor='white', height=500, barmode='group', bargap=0.3, bargroupgap=0.1, showlegend=True, legend=dict(orientation='h', yanchor='bottom', y=-0.15, xanchor='center', x=0.5), hovermode='closest', shapes=vertical_lines)
            fig1.update_xaxes(showgrid=False, gridcolor='lightgray', type='category')
            fig1.update_yaxes(showgrid=True, gridcolor='lightgray', rangemode='tozero')
            charts.append(create_chart_container("İlk 100 Adayın Puan Türü Dağılımı", fig1))
        
        # İlk 1000 - Puan Türü Dağılımı
        if len(df_top1000) > 0:
            top1000_puan = df_top1000.groupby(['yil', 'yerlestigiPuanTuru']).size().reset_index(name='count')
            top1000_puan['yil'] = top1000_puan['yil'].astype(str)
            fig2 = go.Figure()
            colors_puan = {'SAY': '#5DADE2', 'EA': '#52BE80', 'SÖZ': '#EC7063', 'DİL': '#F4D03F'}
            for puan_turu in ['SAY', 'EA', 'SÖZ', 'DİL']:
                data = top1000_puan[top1000_puan['yerlestigiPuanTuru'] == puan_turu]
                if len(data) > 0:
                    fig2.add_trace(go.Bar(x=data['yil'], y=data['count'], name=puan_turu, marker_color=colors_puan.get(puan_turu, '#999'), text=data['count'], textposition='outside', textfont=dict(size=12, color='black', family='Arial Black'), hovertemplate=f'<b>{puan_turu}</b><br>Yıl: %{{x}}<br>Aday: %{{y}}<extra></extra>'))
            fig2.update_layout(title='İlk 1000 Adayın Puan Türü Dağılımı', xaxis_title='', yaxis_title='', plot_bgcolor='white', height=500, barmode='group', bargap=0.3, bargroupgap=0.1, showlegend=True, legend=dict(orientation='h', yanchor='bottom', y=-0.15, xanchor='center', x=0.5), hovermode='closest', shapes=vertical_lines)
            fig2.update_xaxes(showgrid=False, gridcolor='lightgray', type='category')
            fig2.update_yaxes(showgrid=True, gridcolor='lightgray', rangemode='tozero')
            charts.append(create_chart_container("İlk 1000 Adayın Puan Türü Dağılımı", fig2))
        
        # İlk 1000 - Bölüm Analizi
        if len(df_top1000) > 0:
            year_colors = {2023: '#E74C3C', 2024: '#F4D03F', 2025: '#3498DB'}
            for year in sorted(years):
                df_year = df_top1000[df_top1000['yil'] == year]
                if len(df_year) > 0:
                    program_counts = df_year.groupby('programAdi').size().reset_index(name='count')
                    program_counts = program_counts.sort_values('count', ascending=True).tail(10)
                    total = len(df_year)
                    fig3 = go.Figure()
                    fig3.add_trace(go.Bar(y=program_counts['programAdi'], x=program_counts['count'], orientation='h', marker_color=year_colors.get(year, '#999'), text=program_counts['count'], textposition='outside', textfont=dict(size=11, color='black', family='Arial Black'), hovertemplate='<b>%{y}</b><br>Aday: %{x}<extra></extra>'))
                    fig3.update_layout(title=f'{year} Yılı<br>İlk 1000: {total} aday', xaxis_title='Aday Sayısı', yaxis_title='Bölümler', plot_bgcolor='white', height=max(400, len(program_counts) * 40), showlegend=False, margin=dict(l=300))
                    fig3.update_xaxes(showgrid=True, gridcolor='lightgray')
                    fig3.update_yaxes(showgrid=False)
                    charts.append(create_chart_container(f"İlk 1000 Adayın Yerleştiği Bölümler - {year}", fig3))
        
        # İlk 100 - Circlify Grafiği
        if len(df_top100) > 0:
            try:
                import circlify
                program_counts_all = df_top100.groupby('programAdi').size().reset_index(name='count')
                program_counts_all = program_counts_all.sort_values('count', ascending=False).head(10)
                data = {row['programAdi']: row['count'] for _, row in program_counts_all.iterrows()}
                items = [{"id": k, "datum": v} for k, v in data.items()]
                circles = circlify.circlify(items, show_enclosure=False, target_enclosure=circlify.Circle(x=0, y=0, r=1.0))
                circles = sorted(circles, key=lambda c: c.r, reverse=True)
                palette = ["#4E79A7", "#F28E2B", "#E15759", "#76B7B2", "#59A14F", "#EDC948", "#B07AA1", "#9C755F", "#BAB0AB"]
                fig_circ, ax = plt.subplots(figsize=(7, 7), dpi=1000)
                ax.set_aspect("equal")
                ax.axis("off")
                ax.set_xlim(-1.05, 1.05)
                ax.set_ylim(-1.05, 1.05)
                fig_circ.patch.set_facecolor("white")
                ax.set_facecolor("white")
                for spine in ax.spines.values():
                    spine.set_visible(True)
                    spine.set_color("black")
                    spine.set_linewidth(1.2)
                for i, c in enumerate(circles):
                    x, y, r = c.x, c.y, c.r
                    label = c.ex["id"]
                    val = c.ex["datum"]
                    color = palette[i % len(palette)]
                    ax.add_patch(plt.Circle((x, y), r, facecolor=color, edgecolor="#333", linewidth=0.8, alpha=0.95))
                    ax.text(x, y, f"{fill(label, 18)}\n{val} öğrenci", ha="center", va="center", fontsize=10, fontweight="bold", color="white", path_effects=[pe.withStroke(linewidth=2.2, foreground="#222")])
                plt.title("İlk 100 Adayın Bölüm Tercihleri", fontsize=15, fontweight="bold", pad=12, color="#2c3e50")
                plt.tight_layout()
                buf = io.BytesIO()
                fig_circ.savefig(buf, format='png', dpi=1000, bbox_inches='tight', facecolor='white')
                buf.seek(0)
                img_base64 = base64.b64encode(buf.read()).decode()
                plt.close(fig_circ)
                img_element = html.Img(src=f'data:image/png;base64,{img_base64}', style={'width': '100%', 'height': 'auto', 'maxWidth': '700px', 'margin': '0 auto', 'display': 'block'})
                charts.append(create_chart_container("İlk 100 Adayın Bölüm Tercihleri", img_element))
            except ImportError:
                pass
    
    # KKTC: İlk 10.000 analizi
    else:
        df_top10000 = df[df['yerKullanilanBasariSirasi'] <= 10000].copy()
        
        # İlk 10.000 - Puan Türü Dağılımı
        if len(df_top10000) > 0:
            top10000_puan = df_top10000.groupby(['yil', 'yerlestigiPuanTuru']).size().reset_index(name='count')
            top10000_puan['yil'] = top10000_puan['yil'].astype(str)
            fig1 = go.Figure()
            colors_puan = {'SAY': '#5DADE2', 'EA': '#52BE80', 'SÖZ': '#EC7063', 'DİL': '#F4D03F'}
            for puan_turu in ['SAY', 'EA', 'SÖZ', 'DİL']:
                data = top10000_puan[top10000_puan['yerlestigiPuanTuru'] == puan_turu]
                if len(data) > 0:
                    fig1.add_trace(go.Bar(x=data['yil'], y=data['count'], name=puan_turu, marker_color=colors_puan.get(puan_turu, '#999'), text=data['count'], textposition='outside', textfont=dict(size=12, color='black', family='Arial Black'), hovertemplate=f'<b>{puan_turu}</b><br>Yıl: %{{x}}<br>Aday: %{{y}}<extra></extra>'))
            fig1.update_layout(title='İlk 10.000 Adayın Puan Türü Dağılımı', xaxis_title='', yaxis_title='Kişi', plot_bgcolor='white', height=500, barmode='group', bargap=0.3, bargroupgap=0.1, showlegend=True, legend=dict(orientation='h', yanchor='bottom', y=-0.15, xanchor='center', x=0.5), hovermode='closest', shapes=vertical_lines)
            fig1.update_xaxes(showgrid=False, gridcolor='lightgray', type='category')
            fig1.update_yaxes(showgrid=True, gridcolor='lightgray', rangemode='tozero')
            charts.append(create_chart_container("İlk 10.000 Adayın Puan Türü Dağılımı", fig1))
        
        # İlk 10.000 - Bölüm Analizi
        if len(df_top10000) > 0:
            year_colors = {2023: '#E74C3C', 2024: '#F4D03F', 2025: '#3498DB'}
            for year in sorted(years):
                df_year = df_top10000[df_top10000['yil'] == year]
                if len(df_year) > 0:
                    program_counts = df_year.groupby('programAdi').size().reset_index(name='count')
                    program_counts = program_counts.sort_values('count', ascending=True).tail(10)
                    total = len(df_year)
                    fig3 = go.Figure()
                    fig3.add_trace(go.Bar(y=program_counts['programAdi'], x=program_counts['count'], orientation='h', marker_color=year_colors.get(year, '#999'), text=program_counts['count'], textposition='outside', textfont=dict(size=11, color='black', family='Arial Black'), hovertemplate='<b>%{y}</b><br>Aday: %{x}<extra></extra>'))
                    fig3.update_layout(title=f'{year} Yılı<br>İlk 10.000: {total} aday', xaxis_title='Aday Sayısı', yaxis_title='Bölümler', plot_bgcolor='white', height=max(400, len(program_counts) * 40), showlegend=False, margin=dict(l=300))
                    fig3.update_xaxes(showgrid=True, gridcolor='lightgray')
                    fig3.update_yaxes(showgrid=False)
                    charts.append(create_chart_container(f"İlk 10.000 Adayın Yerleştiği Bölümler - {year}", fig3))
        
        # İlk 10.000 - Circlify Grafiği (TÜM YILLAR OVERALL)
        if len(df_top10000) > 0:
            try:
                import circlify
                program_counts_all = df_top10000.groupby('programAdi').size().reset_index(name='count')
                program_counts_all = program_counts_all.sort_values('count', ascending=False).head(10)
                data = {row['programAdi']: row['count'] for _, row in program_counts_all.iterrows()}
                items = [{"id": k, "datum": v} for k, v in data.items()]
                circles = circlify.circlify(items, show_enclosure=False, target_enclosure=circlify.Circle(x=0, y=0, r=1.0))
                circles = sorted(circles, key=lambda c: c.r, reverse=True)
                palette = ["#4E79A7", "#F28E2B", "#E15759", "#76B7B2", "#59A14F", "#EDC948", "#B07AA1", "#9C755F", "#BAB0AB"]
                fig_circ, ax = plt.subplots(figsize=(7, 7), dpi=1000)
                ax.set_aspect("equal")
                ax.axis("off")
                ax.set_xlim(-1.05, 1.05)
                ax.set_ylim(-1.05, 1.05)
                fig_circ.patch.set_facecolor("white")
                ax.set_facecolor("white")
                for spine in ax.spines.values():
                    spine.set_visible(True)
                    spine.set_color("black")
                    spine.set_linewidth(1.2)
                for i, c in enumerate(circles):
                    x, y, r = c.x, c.y, c.r
                    label = c.ex["id"]
                    val = c.ex["datum"]
                    color = palette[i % len(palette)]
                    ax.add_patch(plt.Circle((x, y), r, facecolor=color, edgecolor="#333", linewidth=0.8, alpha=0.95))
                    ax.text(x, y, f"{fill(label, 18)}\n{val} öğrenci", ha="center", va="center", fontsize=10, fontweight="bold", color="white", path_effects=[pe.withStroke(linewidth=2.2, foreground="#222")])
                plt.title("İlk 10.000 Adayın Bölüm Tercihleri", fontsize=15, fontweight="bold", pad=12, color="#2c3e50")
                plt.tight_layout()
                buf = io.BytesIO()
                fig_circ.savefig(buf, format='png', dpi=1000, bbox_inches='tight', facecolor='white')
                buf.seek(0)
                img_base64 = base64.b64encode(buf.read()).decode()
                plt.close(fig_circ)
                img_element = html.Img(src=f'data:image/png;base64,{img_base64}', style={'width': '100%', 'height': 'auto', 'maxWidth': '700px', 'margin': '0 auto', 'display': 'block'})
                charts.append(create_chart_container("İlk 10.000 Adayın Bölüm Tercihleri", img_element))
            except ImportError:
                pass
    
    if not charts:
        return [html.Div("Yeterli veri yok", style={'textAlign': 'center', 'padding': '100px', 'color': '#94a3b8', 'fontSize': '18px'})]
    return charts
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from textwrap import fill
    import matplotlib.patheffects as pe
    charts = []
    
    if 'programAdi' in df.columns:
        df['programAdi'] = df['programAdi'].str.replace(r'\(İNGİLİZCE\)', '', regex=True)
        df['programAdi'] = df['programAdi'].str.replace(r'\(INGILIZCE\)', '', regex=True)
        df['programAdi'] = df['programAdi'].str.strip()
        
    if 'yerKullanilanBasariSirasi' not in df.columns:
        return [html.Div("Sıralama verisi bulunamadı", style={'textAlign': 'center', 'padding': '100px', 'color': '#94a3b8', 'fontSize': '18px'})]
    
    sorted_years = sorted(years)
    vertical_lines = []
    for i in range(len(sorted_years) - 1):
        vertical_lines.append(dict(type='line', x0=i + 0.5, x1=i + 0.5, y0=0, y1=1, yref='paper', line=dict(color='lightgray', width=2, dash='dash')))
    
    # ANKARA: İlk 100 ve İlk 1000 analizi
    if kampus == 'ankara':
        df_top100 = df[df['yerKullanilanBasariSirasi'] <= 100].copy()
        df_top1000 = df[df['yerKullanilanBasariSirasi'] <= 1000].copy()
        
        # İlk 100 - Puan Türü Dağılımı
        if len(df_top100) > 0:
            top100_puan = df_top100.groupby(['yil', 'yerlestigiPuanTuru']).size().reset_index(name='count')
            top100_puan['yil'] = top100_puan['yil'].astype(str)
            fig1 = go.Figure()
            colors_puan = {'SAY': '#5DADE2', 'EA': '#52BE80', 'SÖZ': '#EC7063', 'DİL': '#F4D03F'}
            for puan_turu in ['SAY', 'EA', 'SÖZ', 'DİL']:
                data = top100_puan[top100_puan['yerlestigiPuanTuru'] == puan_turu]
                if len(data) > 0:
                    fig1.add_trace(go.Bar(x=data['yil'], y=data['count'], name=puan_turu, marker_color=colors_puan.get(puan_turu, '#999'), text=data['count'], textposition='outside', textfont=dict(size=12, color='black', family='Arial Black'), hovertemplate=f'<b>{puan_turu}</b><br>Yıl: %{{x}}<br>Aday: %{{y}}<extra></extra>'))
            fig1.update_layout(title='İlk 100 Adayın Puan Türü Dağılımı', xaxis_title='', yaxis_title='Kişi', plot_bgcolor='white', height=500, barmode='group', bargap=0.3, bargroupgap=0.1, showlegend=True, legend=dict(orientation='h', yanchor='bottom', y=-0.15, xanchor='center', x=0.5), hovermode='closest', shapes=vertical_lines)
            fig1.update_xaxes(showgrid=False, gridcolor='lightgray', type='category')
            fig1.update_yaxes(showgrid=True, gridcolor='lightgray', rangemode='tozero')
            charts.append(create_chart_container("İlk 100 Adayın Puan Türü Dağılımı", fig1))
        
        # İlk 1000 - Puan Türü Dağılımı
        if len(df_top1000) > 0:
            top1000_puan = df_top1000.groupby(['yil', 'yerlestigiPuanTuru']).size().reset_index(name='count')
            top1000_puan['yil'] = top1000_puan['yil'].astype(str)
            fig2 = go.Figure()
            colors_puan = {'SAY': '#5DADE2', 'EA': '#52BE80', 'SÖZ': '#EC7063', 'DİL': '#F4D03F'}
            for puan_turu in ['SAY', 'EA', 'SÖZ', 'DİL']:
                data = top1000_puan[top1000_puan['yerlestigiPuanTuru'] == puan_turu]
                if len(data) > 0:
                    fig2.add_trace(go.Bar(x=data['yil'], y=data['count'], name=puan_turu, marker_color=colors_puan.get(puan_turu, '#999'), text=data['count'], textposition='outside', textfont=dict(size=12, color='black', family='Arial Black'), hovertemplate=f'<b>{puan_turu}</b><br>Yıl: %{{x}}<br>Aday: %{{y}}<extra></extra>'))
            fig2.update_layout(title='İlk 1000 Adayın Puan Türü Dağılımı', xaxis_title='', yaxis_title='', plot_bgcolor='white', height=500, barmode='group', bargap=0.3, bargroupgap=0.1, showlegend=True, legend=dict(orientation='h', yanchor='bottom', y=-0.15, xanchor='center', x=0.5), hovermode='closest', shapes=vertical_lines)
            fig2.update_xaxes(showgrid=False, gridcolor='lightgray', type='category')
            fig2.update_yaxes(showgrid=True, gridcolor='lightgray', rangemode='tozero')
            charts.append(create_chart_container("İlk 1000 Adayın Puan Türü Dağılımı", fig2))
        
        # İlk 1000 - Bölüm Analizi
        if len(df_top1000) > 0:
            year_colors = {2023: '#E74C3C', 2024: '#F4D03F', 2025: '#3498DB'}
            for year in sorted(years):
                df_year = df_top1000[df_top1000['yil'] == year]
                if len(df_year) > 0:
                    program_counts = df_year.groupby('programAdi').size().reset_index(name='count')
                    program_counts = program_counts.sort_values('count', ascending=True).tail(10)
                    total = len(df_year)
                    fig3 = go.Figure()
                    fig3.add_trace(go.Bar(y=program_counts['programAdi'], x=program_counts['count'], orientation='h', marker_color=year_colors.get(year, '#999'), text=program_counts['count'], textposition='outside', textfont=dict(size=11, color='black', family='Arial Black'), hovertemplate='<b>%{y}</b><br>Aday: %{x}<extra></extra>'))
                    fig3.update_layout(title=f'{year} Yılı<br>İlk 1000: {total} aday', xaxis_title='Aday Sayısı', yaxis_title='Bölümler', plot_bgcolor='white', height=max(400, len(program_counts) * 40), showlegend=False, margin=dict(l=300))
                    fig3.update_xaxes(showgrid=True, gridcolor='lightgray')
                    fig3.update_yaxes(showgrid=False)
                    charts.append(create_chart_container(f"İlk 1000 Adayın Yerleştiği Bölümler - {year}", fig3))
        
        # İlk 100 - Circlify Grafiği
        if len(df_top100) > 0:
            try:
                import circlify
                program_counts_all = df_top100.groupby('programAdi').size().reset_index(name='count')
                program_counts_all = program_counts_all.sort_values('count', ascending=False).head(10)
                data = {row['programAdi']: row['count'] for _, row in program_counts_all.iterrows()}
                items = [{"id": k, "datum": v} for k, v in data.items()]
                circles = circlify.circlify(items, show_enclosure=False, target_enclosure=circlify.Circle(x=0, y=0, r=1.0))
                circles = sorted(circles, key=lambda c: c.r, reverse=True)
                palette = ["#4E79A7", "#F28E2B", "#E15759", "#76B7B2", "#59A14F", "#EDC948", "#B07AA1", "#9C755F", "#BAB0AB"]
                fig_circ, ax = plt.subplots(figsize=(7, 7), dpi=1000)
                ax.set_aspect("equal")
                ax.axis("off")
                ax.set_xlim(-1.05, 1.05)
                ax.set_ylim(-1.05, 1.05)
                fig_circ.patch.set_facecolor("white")
                ax.set_facecolor("white")
                for spine in ax.spines.values():
                    spine.set_visible(True)
                    spine.set_color("black")
                    spine.set_linewidth(1.2)
                for i, c in enumerate(circles):
                    x, y, r = c.x, c.y, c.r
                    label = c.ex["id"]
                    val = c.ex["datum"]
                    color = palette[i % len(palette)]
                    ax.add_patch(plt.Circle((x, y), r, facecolor=color, edgecolor="#333", linewidth=0.8, alpha=0.95))
                    ax.text(x, y, f"{fill(label, 18)}\n{val} öğrenci", ha="center", va="center", fontsize=10, fontweight="bold", color="white", path_effects=[pe.withStroke(linewidth=2.2, foreground="#222")])
                plt.title("İlk 100 Adayın Bölüm Tercihleri", fontsize=15, fontweight="bold", pad=12, color="#2c3e50")
                plt.tight_layout()
                buf = io.BytesIO()
                fig_circ.savefig(buf, format='png', dpi=1000, bbox_inches='tight', facecolor='white')
                buf.seek(0)
                img_base64 = base64.b64encode(buf.read()).decode()
                plt.close(fig_circ)
                img_element = html.Img(src=f'data:image/png;base64,{img_base64}', style={'width': '100%', 'height': 'auto', 'maxWidth': '700px', 'margin': '0 auto', 'display': 'block'})
                charts.append(create_chart_container("İlk 100 Adayın Bölüm Tercihleri", img_element))
            except ImportError:
                pass
    
    # KKTC: İlk 10.000 analizi
    else:
        df_top10000 = df[df['yerKullanilanBasariSirasi'] <= 10000].copy()
        
        # İlk 10.000 - Puan Türü Dağılımı
        if len(df_top10000) > 0:
            top10000_puan = df_top10000.groupby(['yil', 'yerlestigiPuanTuru']).size().reset_index(name='count')
            top10000_puan['yil'] = top10000_puan['yil'].astype(str)
            fig1 = go.Figure()
            colors_puan = {'SAY': '#5DADE2', 'EA': '#52BE80', 'SÖZ': '#EC7063', 'DİL': '#F4D03F'}
            for puan_turu in ['SAY', 'EA', 'SÖZ', 'DİL']:
                data = top10000_puan[top10000_puan['yerlestigiPuanTuru'] == puan_turu]
                if len(data) > 0:
                    fig1.add_trace(go.Bar(x=data['yil'], y=data['count'], name=puan_turu, marker_color=colors_puan.get(puan_turu, '#999'), text=data['count'], textposition='outside', textfont=dict(size=12, color='black', family='Arial Black'), hovertemplate=f'<b>{puan_turu}</b><br>Yıl: %{{x}}<br>Aday: %{{y}}<extra></extra>'))
            fig1.update_layout(title='İlk 10.000 Adayın Puan Türü Dağılımı', xaxis_title='', yaxis_title='Kişi', plot_bgcolor='white', height=500, barmode='group', bargap=0.3, bargroupgap=0.1, showlegend=True, legend=dict(orientation='h', yanchor='bottom', y=-0.15, xanchor='center', x=0.5), hovermode='closest', shapes=vertical_lines)
            fig1.update_xaxes(showgrid=False, gridcolor='lightgray', type='category')
            fig1.update_yaxes(showgrid=True, gridcolor='lightgray', rangemode='tozero')
            charts.append(create_chart_container("İlk 10.000 Adayın Puan Türü Dağılımı", fig1))
        
        # İlk 10.000 - Bölüm Analizi
        if len(df_top10000) > 0:
            year_colors = {2023: '#E74C3C', 2024: '#F4D03F', 2025: '#3498DB'}
            for year in sorted(years):
                df_year = df_top10000[df_top10000['yil'] == year]
                if len(df_year) > 0:
                    program_counts = df_year.groupby('programAdi').size().reset_index(name='count')
                    program_counts = program_counts.sort_values('count', ascending=True).tail(10)
                    total = len(df_year)
                    fig3 = go.Figure()
                    fig3.add_trace(go.Bar(y=program_counts['programAdi'], x=program_counts['count'], orientation='h', marker_color=year_colors.get(year, '#999'), text=program_counts['count'], textposition='outside', textfont=dict(size=11, color='black', family='Arial Black'), hovertemplate='<b>%{y}</b><br>Aday: %{x}<extra></extra>'))
                    fig3.update_layout(title=f'{year} Yılı<br>İlk 10.000: {total} aday', xaxis_title='Aday Sayısı', yaxis_title='Bölümler', plot_bgcolor='white', height=max(400, len(program_counts) * 40), showlegend=False, margin=dict(l=300))
                    fig3.update_xaxes(showgrid=True, gridcolor='lightgray')
                    fig3.update_yaxes(showgrid=False)
                    charts.append(create_chart_container(f"İlk 10.000 Adayın Yerleştiği Bölümler - {year}", fig3))
    
    if not charts:
        return [html.Div("Yeterli veri yok", style={'textAlign': 'center', 'padding': '100px', 'color': '#94a3b8', 'fontSize': '18px'})]
    return charts

######################################################################################################################################################################################################################################


def create_tercih_analizi(df, years):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from textwrap import fill
    import matplotlib.patheffects as pe
    
    charts = []
    
    if 'programAdi' in df.columns:
        df['programAdi'] = df['programAdi'].str.replace(r'\(İNGİLİZCE\)', '', regex=True)
        df['programAdi'] = df['programAdi'].str.replace(r'\(INGILIZCE\)', '', regex=True)
        df['programAdi'] = df['programAdi'].str.strip()
        
    colors_alan = {'SAY': '#2563EB', 'DİL': '#F59E0B', 'SÖZ': '#EF4444', 'EA': '#10B981'}
    colors_basari = ['#059669', '#3B82F6', '#8B5CF6', '#EF4444']
    
    
        
    required_cols = ['tercihSirasi', 'yerKullanilanBasariSirasi', 'yerlestigiPuanTuru']
    if not all(col in df.columns for col in required_cols):
        return [html.Div("Gerekli sütunlar bulunamadı", style={'textAlign': 'center', 'padding': '100px', 'color': '#94a3b8', 'fontSize': '18px'})]
    
    for year in sorted(years):
        df_year = df[df['yil'] == year].copy()
        
        if len(df_year) == 0:
            continue
        
        df_tercih = df_year[(df_year['tercihSirasi'] >= 1) & (df_year['tercihSirasi'] <= 10)].groupby('tercihSirasi').size().reset_index(name='ogrenci_sayisi')
        df_tercih.columns = ['tercih_sirasi', 'ogrenci_sayisi']
        df_tercih['oran'] = (df_tercih['ogrenci_sayisi'] / df_tercih['ogrenci_sayisi'].sum() * 100).round(1)
        
        def basari_grubu(sira):
            if sira <= 1000:
                return 'İlk 1000'
            elif sira <= 5000:
                return 'İlk 5000'
            elif sira <= 10000:
                return 'İlk 10000'
            else:
                return '10000+'
        
        df_year['basari_grubu'] = df_year['yerKullanilanBasariSirasi'].apply(basari_grubu)
        df_basari = df_year.groupby('basari_grubu').agg(
            ogrenci_sayisi=('basari_grubu', 'size'),
            ilk_tercih=('tercihSirasi', lambda x: (x == 1).sum())
        ).reset_index()
        df_basari['ilk_tercih_orani'] = (df_basari['ilk_tercih'] / df_basari['ogrenci_sayisi'] * 100).round(1)
        df_basari.columns = ['grup', 'ogrenci_sayisi', 'ilk_tercih', 'ilk_tercih_orani']
        grup_order = ['İlk 1000', 'İlk 5000', 'İlk 10000', '10000+', 'Bilinmiyor']
        df_basari['grup'] = pd.Categorical(df_basari['grup'], categories=grup_order, ordered=True)
        df_basari = df_basari.sort_values('grup')
        
        df_alan = df_year.groupby('yerlestigiPuanTuru').agg(
            ogrenci_sayisi=('yerlestigiPuanTuru', 'size'),
            ilk_tercih=('tercihSirasi', lambda x: (x == 1).sum()),
            en_iyi_sira=('yerKullanilanBasariSirasi', 'min')
        ).reset_index()
        df_alan['ilk_tercih_orani'] = (df_alan['ilk_tercih'] / df_alan['ogrenci_sayisi'] * 100).round(1)
        df_alan.columns = ['alan', 'ogrenci_sayisi', 'ilk_tercih', 'en_iyi_sira', 'ilk_tercih_orani']
        df_alan = df_alan[df_alan['alan'].isin(['SAY', 'SÖZ', 'EA', 'DİL'])]
        
        fig = plt.figure(figsize=(18, 15))
        fig.suptitle(f'YKS {year} TERCİH SIRASI ANALİZİ', fontsize=18, fontweight='bold', y=1.05, color='#2c3e50')
        
        plt.subplot(3, 3, 1)
        colors_tercih = plt.cm.Blues(np.linspace(0.4, 0.8, len(df_tercih)))
        bars1 = plt.bar(df_tercih['tercih_sirasi'], df_tercih['ogrenci_sayisi'], 
                        color=colors_tercih, edgecolor='white', linewidth=2, alpha=0.8)
        plt.title('Tercih Sırası Dağılımı', fontsize=14, fontweight='bold', pad=15)
        plt.xlabel('Tercih Sırası')
        plt.ylabel('Öğrenci Sayısı')
        plt.grid(True, alpha=0.3)
        
        if len(df_tercih) > 0:
            max_idx = df_tercih['ogrenci_sayisi'].idxmax()
            bars1[max_idx].set_color('#FF6B6B')
            bars1[max_idx].set_edgecolor('#FF0000')
            bars1[max_idx].set_linewidth(3)
        
        for bar, val, oran in zip(bars1, df_tercih['ogrenci_sayisi'], df_tercih['oran']):
            plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 15,
                     f'{val}\n({oran}%)', ha='center', fontweight='bold', fontsize=9)
        
        plt.subplot(3, 3, 2)
        kumulatif = df_tercih['oran'].cumsum()
        plt.plot(df_tercih['tercih_sirasi'], kumulatif, marker='o', linewidth=4, 
                 markersize=8, color='#10B981', markerfacecolor='white', 
                 markeredgewidth=3, markeredgecolor='#10B981')
        plt.fill_between(df_tercih['tercih_sirasi'], kumulatif, alpha=0.4, color='#10B981')
        plt.title('Kümülatif Tercih Dağılımı', fontsize=14, fontweight='bold', pad=15)
        plt.xlabel('Tercih Sırası')
        plt.ylabel('Kümülatif Oran (%)')
        plt.grid(True, alpha=0.3)
        
        if len(df_tercih) >= 3:
            ilk_3_toplam = df_tercih['oran'][:3].sum()
            plt.axhline(y=ilk_3_toplam, color='red', linestyle='--', alpha=0.8, linewidth=2)
            plt.text(6.2, ilk_3_toplam + 2, f'İlk 3 Tercih: %{ilk_3_toplam:.1f}', fontsize=10, color='red', fontweight='bold',
                     bbox=dict(boxstyle="round,pad=0.3", facecolor='white', edgecolor='red', alpha=0.8))
        
        if len(df_tercih) >= 1:
            ilk_tercih_oran = df_tercih['oran'].iloc[0]
            plt.axhline(y=ilk_tercih_oran, color='blue', linestyle='--', alpha=0.8, linewidth=2)
            plt.text(6.2, ilk_tercih_oran + 2, f'İlk Tercih: %{ilk_tercih_oran:.1f}', fontsize=10, color='blue', fontweight='bold',
                     bbox=dict(boxstyle="round,pad=0.3", facecolor='white', edgecolor='blue', alpha=0.8))
        
        for i, (x, y) in enumerate(zip(df_tercih['tercih_sirasi'], kumulatif)):
            if i < 5:
                plt.text(x, y+2, f'{y:.1f}%', ha='center', fontweight='bold', fontsize=9)
        
        plt.ylim(0, 105)
        
        plt.subplot(3, 3, 3)
        bars2 = plt.bar(df_basari['grup'], df_basari['ogrenci_sayisi'], 
                        color=colors_basari[:len(df_basari)], edgecolor='white', linewidth=2)
        plt.title('Başarı Grubuna Göre Dağılım', fontsize=14, fontweight='bold', pad=15)
        plt.ylabel('Öğrenci Sayısı')
        plt.xticks(rotation=45)
        plt.grid(True, alpha=0.3)
        
        for bar, val in zip(bars2, df_basari['ogrenci_sayisi']):
            plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 20,
                     f'{val}', ha='center', fontweight='bold')
        
        plt.subplot(3, 3, 4)
        bars3 = plt.bar(df_basari['grup'], df_basari['ilk_tercih_orani'], 
                        color=colors_basari[:len(df_basari)], edgecolor='white', linewidth=2)
        plt.title('İlk Tercih Durumu', fontsize=14, fontweight='bold', pad=15)
        plt.ylabel('İlk Tercih Oranı (%)')
        plt.xticks(rotation=45)
        plt.grid(True, alpha=0.3)
        
        plt.axhline(y=50, color='red', linestyle='--', alpha=0.7, linewidth=2)
        plt.text(1, 52, 'Eşik: %50', color='red', fontweight='bold')
        
        for bar, val in zip(bars3, df_basari['ilk_tercih_orani']):
            plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1,
                     f'{val}%', ha='center', fontweight='bold')
        
        plt.subplot(3, 3, 5)
        if len(df_alan) > 0:
            alan_colors_list = [colors_alan.get(alan, '#999') for alan in df_alan['alan']]
            bars5 = plt.bar(df_alan['alan'], df_alan['ilk_tercih_orani'], 
                            color=alan_colors_list, edgecolor='white', linewidth=2)
            plt.title('Alan Bazında İlk Tercih Durumu', fontsize=14, fontweight='bold', pad=15)
            plt.ylabel('İlk Tercih Oranı (%)')
            plt.grid(True, alpha=0.3)
            
            max_sadakat_idx = df_alan['ilk_tercih_orani'].idxmax()
            bars5[max_sadakat_idx].set_color('#FFD700')
            bars5[max_sadakat_idx].set_edgecolor('#FF8C00')
            bars5[max_sadakat_idx].set_linewidth(4)
            
            for bar, val in zip(bars5, df_alan['ilk_tercih_orani']):
                plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1,
                         f'{val}%', ha='center', fontweight='bold')
        
        plt.subplot(3, 3, 6)
        if len(df_alan) > 0:
            alan_colors_list = [colors_alan.get(alan, '#999') for alan in df_alan['alan']]
            bars6 = plt.bar(df_alan['alan'], df_alan['en_iyi_sira'], 
                            color=alan_colors_list, edgecolor='white', linewidth=2)
            plt.title('En İyi Başarı Sıraları', fontsize=14, fontweight='bold', pad=15)
            plt.ylabel('En İyi Sıra')
            plt.yscale('log')
            plt.grid(True, alpha=0.3)
            
            say_data = df_alan[df_alan['alan'] == 'SAY']
            if len(say_data) > 0:
                say_idx = list(df_alan['alan']).index('SAY')
                bars6[say_idx].set_color('#FFD700')
                bars6[say_idx].set_edgecolor('#FF0000')
                bars6[say_idx].set_linewidth(4)
            
            for bar, val in zip(bars6, df_alan['en_iyi_sira']):
                plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() * 1.15,
                         f'#{int(val)}', ha='center', fontweight='bold')
        
        plt.tight_layout(pad=3.0)
        plt.subplots_adjust(top=0.96)
        
        for ax in fig.axes:
            ymin, ymax = ax.get_ylim()
            ax.set_ylim(ymin, ymax * 1.15)
        
        buf = io.BytesIO()
        fig.savefig(buf, format='png', dpi=1000, bbox_inches='tight', facecolor='white')
        buf.seek(0)
        img_base64 = base64.b64encode(buf.read()).decode()
        plt.close(fig)
        
        img_element = html.Img(src=f'data:image/png;base64,{img_base64}', style={'width': '100%', 'height': 'auto'})
        charts.append(create_chart_container(f"Detaylı Tercih Analizi - {year}", img_element))
    
    sorted_years = sorted(years)
    
    color_palette = ['#c0392b', '#f39c12', '#2980b9', '#27ae60', '#8e44ad', '#16a085', '#d35400']
    year_colors = {}
    for idx, year in enumerate(sorted_years):
        year_colors[year] = color_palette[idx % len(color_palette)]
    
    all_year_data = {}
    for year in sorted_years:
        df_year = df[df['yil'] == year].copy()
        if len(df_year) > 0:
            df_first_choice = df_year[df_year['tercihSirasi'] == 1]
            top5 = df_first_choice['programAdi'].value_counts().head(5)
            all_year_data[year] = list(zip(top5.index, top5.values))
    
    if all_year_data:
        num_years = len(all_year_data)
        fig_pop = plt.figure(figsize=(18, 6 * num_years))
        
        plt.figtext(0.5, 0.98,
                    "Bu grafik, öğrencilerin ilk tercih olarak en çok seçtiği bölümleri yıllara göre göstermektedir.",
                    ha="center", fontsize=13, color="gray")
        
        for idx, (year, data) in enumerate(sorted(all_year_data.items()), 1):
            ax = plt.subplot(num_years, 1, idx)
            
            if len(data) > 0:
                bölümler = [x[0] for x in data]
                değerler = [x[1] for x in data]
                
                bars = ax.barh(bölümler, değerler, color=year_colors[year], 
                              edgecolor='white', linewidth=2)
                
                ax.set_title(f"{year}", fontsize=16, fontweight="bold", pad=15, loc='left')
                ax.invert_yaxis()
                ax.grid(axis="x", linestyle="--", alpha=0.3)
                ax.set_facecolor("white")
                ax.spines['top'].set_visible(False)
                ax.spines['right'].set_visible(False)
                ax.spines['left'].set_color('#CCCCCC')
                ax.spines['bottom'].set_color('#CCCCCC')
                
                for bar, value in zip(bars, değerler):
                    ax.text(bar.get_width() + max(değerler)*0.02, bar.get_y() + bar.get_height()/2, 
                           str(value), va="center", fontsize=12, fontweight="bold", color="black")
        
        plt.tight_layout(rect=[0, 0, 1, 0.97])
        
        buf = io.BytesIO()
        fig_pop.savefig(buf, format='png', dpi=1000, bbox_inches='tight', facecolor='white')
        buf.seek(0)
        img_base64 = base64.b64encode(buf.read()).decode()
        plt.close(fig_pop)
        
        img_element = html.Img(src=f'data:image/png;base64,{img_base64}', style={'width': '100%', 'height': 'auto'})
        charts.append(create_chart_container(f"En Popüler 5 Bölüm ({min(sorted_years)}-{max(sorted_years)})", img_element))
    
    if not charts:
        return [html.Div("Tercih analizi için yeterli veri yok", style={'textAlign': 'center', 'padding': '100px', 'color': '#94a3b8', 'fontSize': '18px'})]
    
    return charts


if __name__ == '__main__':
    app.run_server(debug=False, host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))
    
    
    