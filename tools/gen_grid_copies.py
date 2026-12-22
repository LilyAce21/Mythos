import re
NL='\r\n'
def rd(p): return open(p,encoding='utf-8',newline='').read()
def wr(p,s): open(p,'w',encoding='utf-8',newline='').write(s)

def classic_block(d):
    start=d.index('    <Style TargetType="{x:Type DetailsViewGameOverview}">')
    end=d.rindex('    </Style>')+len('    </Style>')
    block=d[start:end]
    names='MaxWidth|DisableLogos|Title|SteamLinksBar|GenreFeature|DescSubHeader|SocialSubHeader|TruncateDescription|TrailerClickToPlay'
    block=re.sub(r'DetailsView(%s)\b'%names,r'GridDetails\1',block)
    block=block.replace('<Style TargetType="{x:Type DetailsViewGameOverview}">','<Style x:Key="GridDetailsOverviewStyle" TargetType="{x:Type DetailsViewGameOverview}">',1)
    oldbg='<FadeImage x:Name="PART_ImageBackground"'; assert block.count(oldbg)==1
    block=block.replace(oldbg,'<FadeImage x:Name="GridDetailsBackground" Source="{Binding Game.DisplayBackgroundImageObject}"')
    mw='<Grid MaxWidth="{DynamicResource GridDetailsMaxWidth}" Margin="25,0,50,0" SnapsToDevicePixels="True">'; assert block.count(mw)==1
    block=block.replace(mw,'<Grid Margin="25,0,50,0" SnapsToDevicePixels="True">')
    return block

def cut(s, start_marker, end_marker, include_end=False):
    i=s.index(start_marker); j=s.index(end_marker,i)
    if include_end: j+=len(end_marker)
    return s[:i], s[i:j], s[j:]

def alt_block(block):
    b=block.replace('<Style x:Key="GridDetailsOverviewStyle"','<Style x:Key="GridDetailsOverviewStyleAlt"',1)

    # --- 1. rows on the main grid
    cd_end='</Grid.ColumnDefinitions>'
    i=b.rindex(cd_end,0,b.index('<StackPanel x:Name="TitleMargin"'))  # column defs precede the right stack
    b=b[:i+len(cd_end)]+NL+'                                    <Grid.RowDefinitions><RowDefinition Height="Auto"/><RowDefinition Height="Auto"/><RowDefinition Height="Auto"/></Grid.RowDefinitions>'+b[i+len(cd_end):]

    # --- 2. right stack: drop margin style, re-seat under the media, aligned with the steam links row
    old_open='<StackPanel x:Name="TitleMargin" Grid.Column="1" Grid.Row="0" Tag="{DynamicResource GridDetailsTitle}">'
    assert b.count(old_open)==1
    i=b.index(old_open); s1=b.index('<StackPanel.Style>',i); e1=b.index('</StackPanel.Style>',s1)+len('</StackPanel.Style>')
    b=b[:i]+'<StackPanel x:Name="TitleMargin" Grid.Column="1" Grid.Row="2" Margin="0,15,0,0" VerticalAlignment="Top">'+b[i+len(old_open):s1].rstrip(' ')+b[e1:]
    # --- 3. cut the logo block out of the right stack
    pre,logo,post=cut(b,'<Grid HorizontalAlignment="Center" VerticalAlignment="Top" Margin="0,0,0,20" Tag="{DynamicResource GridDetailsDisableLogos}">','<!-- Action Buttons-->')
    b=pre+post
    # --- 4. reorder: age rating below the buttons
    pre,age,post=cut(b,'<ItemsControl Name="PART_ElemAgeRating"','</ItemsControl>',True)
    b=pre+post
    edit_end='Style="{StaticResource SecondaryButtonMedium}" />'+NL+'                                                </Grid>'
    k=b.index('LOCMythos_Edit')
    k=b.index(edit_end,k)+len(edit_end)
    b=b[:k]+NL+NL+'                                                '+age+b[k:]
    # --- 5. left side: title / media become grid rows; the rest keeps a stack in row 2
    lo='<StackPanel Grid.Column="0" Grid.Row="0" Margin="0,0,50,0">'
    assert b.count(lo)==1
    b=b.replace(lo,'',1)
    tb='<Border Visibility="{Binding ElementName=PART_TextDisplayName, Path=Visibility}" Margin="0,-4,0,20">'
    assert b.count(tb)==1
    b=b.replace(tb,'<Border Grid.Row="0" Grid.Column="0" Visibility="{Binding ElementName=PART_TextDisplayName, Path=Visibility}" Margin="0,-4,50,20">',1)
    # media grid = the first "<Grid>" after the title border
    ti=b.index('Grid.Row="0" Grid.Column="0" Visibility="{Binding ElementName=PART_TextDisplayName')
    tend=b.index('</Border>',ti)+len('</Border>')
    mi=b.index('<Grid>',tend)
    b=b[:mi]+'<Grid Grid.Row="1" Grid.Column="0" Grid.ColumnSpan="2">'+b[mi+len('<Grid>'):]
    lb='<!--<ListBox ItemsSource='
    assert b.count(lb)==1
    li=b.index(lb)
    b=b[:li]+'<StackPanel Grid.Row="2" Grid.Column="0" Margin="0,0,50,0">'+NL+'                                        '+b[li:]
    # --- 6. logo overlay inside the media grid
    al_h='HorizontalAlignment="{PluginSettings Plugin=ExtraMetadataLoader, Path=LogoHorizontalAlignment, FallbackValue=Center}"'
    al_v='VerticalAlignment="{PluginSettings Plugin=ExtraMetadataLoader, Path=LogoVerticalAlignment, FallbackValue=Center}"'
    g1_open='<Grid HorizontalAlignment="Center" VerticalAlignment="Top" Margin="0,0,0,20" Tag="{DynamicResource GridDetailsDisableLogos}">'
    assert logo.startswith(g1_open)
    logo=logo.replace(g1_open,f'<Grid {al_h} {al_v} Tag="{{DynamicResource GridDetailsDisableLogos}}">',1)
    trig='''                                                        <DataTrigger Binding="{Binding Tag, ElementName=TitleMargin}" Value="True">
                                                            <Setter Property="Margin" Value="0,55,0,20"/>
                                                        </DataTrigger>'''.replace('\n',NL)
    assert trig in logo
    logo=logo.replace(trig+NL,'',1)
    g2_open='<Grid Height="200" Margin="5,0,5,20" Tag="{DynamicResource GridDetailsDisableLogos}">'
    assert g2_open in logo
    logo=logo.replace(g2_open,f'<Grid {al_h} {al_v} Tag="{{DynamicResource GridDetailsDisableLogos}}">',1)
    el='<Border x:Name="ExtraMetadataLoader_LogoLoaderControlGrid" VerticalAlignment="Center" HorizontalAlignment="Center">'
    assert el in logo
    overlay=('<!-- Game logo / cover overlaid on the background image; placed by ExtraMetadataLoader\'s logo alignment setting -->'+NL+
 '                                                <Grid Margin="30" IsHitTestVisible="False">'+NL+
 '''                                                    <Grid.Style>
                                                        <Style TargetType="Grid">
                                                            <Setter Property="Visibility" Value="Visible"/>
                                                            <Style.Triggers>
                                                                <DataTrigger Binding="{Binding ElementName=ExtraMetadataLoader_VideoLoaderControl, Path=Content.SettingsModel.Settings.IsVideoPlaying, FallbackValue=False}" Value="True">
                                                                    <Setter Property="Visibility" Value="Collapsed"/>
                                                                </DataTrigger>
                                                            </Style.Triggers>
                                                        </Style>
                                                    </Grid.Style>'''.replace('\n',NL)+NL+
 logo.rstrip()+NL+'                                                </Grid>'+NL+NL+'                                                ')
    wo=('<Grid IsHitTestVisible="False" Tag="{DynamicResource GridDetailsLogoOnBackground}">'+NL+
        '                                                    <Grid.Style><Style TargetType="Grid"><Setter Property="Visibility" Value="Visible"/><Style.Triggers>'
        '<DataTrigger Binding="{Binding Tag, RelativeSource={RelativeSource Self}}" Value="False"><Setter Property="Visibility" Value="Collapsed"/></DataTrigger>'
        '</Style.Triggers></Style></Grid.Style>'+NL+'                                                    ')
    overlay=overlay.rstrip(' ').rstrip(NL)
    overlay=wo+overlay+NL+'                                                </Grid>'+NL+NL+'                                                '
    anchor=re.compile(r'<Grid>\r\n\s*<Border BorderBrush="\{DynamicResource ContentBorderBrushOverlay\}"\r\n\s*BorderThickness="1"\r\n\s*CornerRadius="\{DynamicResource VideoCornerRadius\}"')
    ms=[m for m in anchor.finditer(b)]
    assert len(ms)==1, len(ms)
    b=b[:ms[0].start()]+overlay+b[ms[0].start():]
    return b

if __name__=='__main__':
    d=rd('../tools/GridCopySource_DetailsViewGameOverview.xaml')  # pristine details view (grid copies must not inherit details-view-only changes)
    g=open('/tmp/grid_orig.xaml',encoding='utf-8',newline='').read()
    if 'xmlns:system=' not in g:
        i=g.index('xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"'); j=g.index('"',i+len('xmlns:x="'))+1
        g=g[:j]+NL+'                    xmlns:system="clr-namespace:System;assembly=mscorlib"'+g[j:]
    cl=classic_block(d)
    al=alt_block(cl)
    i=g.rindex('</ResourceDictionary>')
    g=(g[:i]+NL+'    <!-- Full Details Overview hosted in Grid View (toggle: GridViewDetailsOverview). Copy of DetailsViewGameOverview with its own GridDetails* settings. -->'+NL+cl+NL+
       NL+'    <!-- Same panel with the wide layout: media spans the full width, logo sits in the background image, right column starts under it (toggle: GridDetailsLogoInBackground). -->'+NL+al+NL+g[i:])
    wr('Views/GridViewGameOverview.xaml',g)
