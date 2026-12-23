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

def alt_block(block, hero=False):
    b=block.replace('<Style x:Key="GridDetailsOverviewStyle"','<Style x:Key="GridDetailsOverviewStyle%s"'%('Hero' if hero else 'Alt'),1)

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
    if hero:
        return apply_hero(b, logo)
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

INDENT=' '*48
def _cut(b, start, end, include_end=False):
    i=b.index(start); j=b.index(end,i)+(len(end) if include_end else 0)
    return b[:i], b[i:j], b[j:]


def _smoother(t): return t*t*t*(t*(6*t-15)+10)
HFADE=''.join('{I}                    <GradientStop Color="#%02X000000" Offset="%.2f"/>\n'%(round(0.9*(1-_smoother(i/20))*255), i/20) for i in range(21))
VFADE=''.join('{I}                <GradientStop Color="#%02X000000" Offset="%.2f"/>\n'%(round((1-0.72*_smoother(i/20))*255), i/20) for i in range(21))
def _composite(extra_attr='', mask=''):
    return ('{I}        <StackPanel Orientation="Horizontal" '+extra_attr+'>\n'+mask+
'{I}            <Rectangle Fill="{{DynamicResource PopupBackgroundBrush}}">\n'
'{I}                <Rectangle.Width>\n'
'{I}                    <MultiBinding Converter="{{StaticResource MathConverter}}" ConverterParameter="Max(x,y)+60">\n'
'{I}                        <Binding Path="ActualWidth" ElementName="GridHeroInfo"/>\n'
'{I}                        <Binding Path="ActualWidth" ElementName="GridHeroLogoBox"/>\n'
'{I}                    </MultiBinding>\n'
'{I}                </Rectangle.Width>\n'
'{I}                <Rectangle.OpacityMask>\n'
'{I}                    <LinearGradientBrush StartPoint="0,0.5" EndPoint="1,0.5">\n'
'{I}                        <GradientStop Color="#FF000000" Offset="0"/>\n'
'{I}                        <GradientStop Color="#E6000000" Offset="1"/>\n'
'{I}                    </LinearGradientBrush>\n'
'{I}                </Rectangle.OpacityMask>\n'
'{I}            </Rectangle>\n'
'{I}            <Rectangle Fill="{{DynamicResource PopupBackgroundBrush}}" Width="{{Binding Path=Width, ElementName=HeroFadeProbe}}">\n'
'{I}                <Rectangle.OpacityMask>\n'
'{I}                    <LinearGradientBrush StartPoint="0,0.5" EndPoint="1,0.5">\n'+HFADE+
'{I}                    </LinearGradientBrush>\n'
'{I}                </Rectangle.OpacityMask>\n'
'{I}            </Rectangle>\n'
'{I}        </StackPanel>\n')
DARK=('{I}    <!-- Darkening: down the whole left side. Solid behind the logo and info text (not the buttons), a long eased fade to the right,\n'
'{I}         and a soft fade (never to zero) going up past the logo. -->\n'
'{I}    <Grid IsHitTestVisible="False" HorizontalAlignment="Left" VerticalAlignment="Stretch">\n'
'{I}        <Grid.Opacity>\n'
'{I}            <Binding Path="Width" ElementName="HeroDarknessProbe" Converter="{{StaticResource MathConverter}}" ConverterParameter="x/100"/>\n'
'{I}        </Grid.Opacity>\n'
'{I}        <Grid.RowDefinitions><RowDefinition Height="*"/><RowDefinition Height="Auto"/></Grid.RowDefinitions>\n'
+_composite('Grid.Row="0"', '{I}            <StackPanel.OpacityMask>\n{I}            <LinearGradientBrush StartPoint="0.5,1" EndPoint="0.5,0">\n'+VFADE+'{I}            </LinearGradientBrush>\n{I}            </StackPanel.OpacityMask>\n').replace('<StackPanel Orientation="Horizontal" Grid.Row="0">','<StackPanel Grid.Row="0" Orientation="Horizontal">')
+_composite('Grid.Row="1"', '{I}            <StackPanel.Height>\n{I}                <Binding Path="ActualHeight" ElementName="GridHeroHeader" Converter="{{StaticResource MathConverter}}" ConverterParameter="x+110"/>\n{I}            </StackPanel.Height>\n')
+'{I}    </Grid>\n')

def apply_hero(b, logo):
    # --- cut the play/install + manage/settings buttons out of the right column
    play_i=b.index('<Button Name="PART_ButtonPlayAction"')
    gs=b.rindex('<Grid>',0,play_i)
    edit_end='Style="{StaticResource SecondaryButtonMedium}" />'+NL+'                                                </Grid>'
    k=b.index('LOCMythos_Edit'); ge=b.index(edit_end,k)+len(edit_end)
    buttons=b[gs:ge]; b=b[:gs]+b[ge:]
    play_end=buttons.index('</Grid>')+len('</Grid>')
    play_grid=buttons[:play_end]; more_grid=buttons[play_end:].strip()
    more_grid=more_grid.replace('Width="300" Margin="0,10,0,10"','Width="300" Margin="14,0,0,0"',1).replace('VerticalAlignment="Top"','VerticalAlignment="Center"',1)

    # --- cut developers/publishers and release date rows out of the stats list
    pre,devpub,post=_cut(b,'<!-- Developers -->','<!-- Source -->'); b=pre+post
    pre,rel,post=_cut(b,'<!-- Release Date -->','<!-- Region -->'); b=pre+post
    def tidy(t):
        t=t.replace('Padding="0,11,0,11" BorderBrush="{DynamicResource ContentBorderBrushOverlay}" BorderThickness="0,0,0,1"','Padding="0" BorderThickness="0"')
        t=t.replace('HorizontalAlignment="Right" Margin="0,-4,4,0"','HorizontalAlignment="Left" Margin="0"').replace('HorizontalAlignment="Right" Margin="0,0,4,0"','HorizontalAlignment="Left" Margin="0"')
        return t
    devpub=tidy(devpub); rel=tidy(rel)
    devpub=devpub.replace('<Label Grid.Column="0" Content="{DynamicResource LOCDeveloperLabel}" VerticalAlignment="Center"/>','<Label Grid.Column="0" Content="{DynamicResource LOCDeveloperLabel}" Visibility="Collapsed"/>')
    devpub=devpub.replace('<Label Grid.Column="0" Content="{DynamicResource LOCPublisherLabel}" VerticalAlignment="Center"/>','<Label Grid.Column="0" Content="{DynamicResource LOCPublisherLabel}" Foreground="{DynamicResource TextBrushDarker}" Margin="0,0,8,0" Padding="0" VerticalAlignment="Center"/>')
    rel=rel.replace('<Label Grid.Column="0" Content="{DynamicResource LOCGameReleaseDateTitle}" VerticalAlignment="Center"/>','<Label Grid.Column="0" Content="{DynamicResource LOCGameReleaseDateTitle}" Visibility="Collapsed"/>')
    rel=rel.replace('<Button Grid.Column="1" Name="PART_ButtonReleaseDate" HorizontalAlignment="Left" Margin="0"/>','<Button Grid.Column="1" Name="PART_ButtonReleaseDate" HorizontalAlignment="Left" Style="{StaticResource PropertyItemButton}"/>')
    assert 'PropertyItemButton' in rel
    devpub=devpub.replace('Foreground="{DynamicResource TextBrushDarker}" Margin="0,0,8,0" Padding="0" VerticalAlignment="Center"/>','Foreground="{DynamicResource TextBrushDarker}" Margin="0,4,12,0" Padding="0" VerticalAlignment="Top"/>')
    pre,pubs_split,post=None,None,None
    d_i=devpub.index('<Border x:Name="PART_ElemDevelopers"'); p_i=devpub.index('<!-- Publishers -->')
    dev_border=devpub[d_i:p_i].rstrip(); pub_border=devpub[devpub.index('<Border x:Name="PART_ElemPublishers"'):].rstrip()
    rel_border=rel[rel.index('<Border x:Name="PART_ElemReleaseDate"'):].rstrip()

    # --- genres / features block leaves the left column
    pre,gf,post=_cut(b,'<Grid Tag="{DynamicResource GridDetailsGenreFeature}"','<!-- SuccessStory-->'); b=pre.rstrip(' ')+post
    b=b.replace('<StackPanel Margin="0,0,0,40"'+NL+'                                                        HorizontalAlignment="Stretch"','<StackPanel Margin="0,25,0,40"'+NL+'                                                        HorizontalAlignment="Stretch"',1)
    feat=r"""<StackPanel x:Name="PART_ElemFeatures" Margin="0,0,0,10" Tag="{DynamicResource GridDetailsGenreFeature}">
                                            <StackPanel.Style>
                                                <Style TargetType="{x:Type StackPanel}">
                                                    <Setter Property="Visibility" Value="Visible"/>
                                                    <Style.Triggers>
                                                        <DataTrigger Binding="{Binding Tag, RelativeSource={RelativeSource Self}}" Value="False">
                                                            <Setter Property="Visibility" Value="Collapsed"/>
                                                        </DataTrigger>
                                                        <DataTrigger Binding="{Settings DetailsVisibility.Features}" Value="False">
                                                            <Setter Property="Visibility" Value="Collapsed"/>
                                                        </DataTrigger>
                                                    </Style.Triggers>
                                                </Style>
                                            </StackPanel.Style>
                                            <TextBlock Text="{StaticResource LOCFeaturesLabel}" Foreground="{DynamicResource SubtalBrush}" FontWeight="Regular" FontSize="13" Margin="0,0,0,10" />
                                            <ItemsControl ItemsSource="{Binding Game.Features}" Margin="0">
                                                <ItemsControl.ItemsPanel>
                                                    <ItemsPanelTemplate>
                                                        <WrapPanel Orientation="Horizontal" />
                                                    </ItemsPanelTemplate>
                                                </ItemsControl.ItemsPanel>
                                                <ItemsControl.ItemTemplate>
                                                    <DataTemplate>
                                                        <Button Content="{Binding Name}" Style="{StaticResource FilterItemTagButton}"
                                                                Command="{Binding RelativeSource={RelativeSource AncestorType=ItemsControl}, Path=DataContext.SetFeatureFilterCommand}"
                                                                CommandParameter="{Binding}" />
                                                    </DataTemplate>
                                                </ItemsControl.ItemTemplate>
                                            </ItemsControl>
                                        </StackPanel>""".replace('\n',NL)
    rs=b.index('<!--Right Side Ends-->'); close=b.rindex('</StackPanel>',0,rs)
    b=b[:close]+feat+NL+'                                    '+b[close:]

    # --- banner proportion (shorter than 16:9 crops the artwork instead of letterboxing it)
    b=b.replace('<Rectangle Width="16" Height="9"','<Rectangle Width="100" Height="{DynamicResource GridDetailsHeroBannerHeight}"')
    b=b.replace('<Grid Grid.Row="1" Grid.Column="0" Grid.ColumnSpan="2">','<Grid x:Name="GridHeroMedia" Grid.Row="1" Grid.Column="0" Grid.ColumnSpan="2">',1)

    # --- logo for the header: left aligned, sits on the bottom of a fixed box above the info
    g1=logo.index('<Grid HorizontalAlignment="{PluginSettings'); g2=logo.index('<Grid HorizontalAlignment="{PluginSettings',g1+10)
    logo=logo[g2:]
    logo=logo.replace('Tag="{DynamicResource GridDetailsDisableLogos}"','Tag="False"',1)
    logo=re.sub(r'HorizontalAlignment="\{PluginSettings Plugin=ExtraMetadataLoader, Path=LogoHorizontalAlignment, FallbackValue=Center\}" VerticalAlignment="\{PluginSettings Plugin=ExtraMetadataLoader, Path=LogoVerticalAlignment, FallbackValue=Center\}"','HorizontalAlignment="Left" VerticalAlignment="Bottom"',logo)

    I=INDENT
    genre_chips=f"""<Grid MaxHeight="42" ClipToBounds="True" Margin="0,0,0,16" Tag="{{DynamicResource GridDetailsHeroGenres}}">
{I}        <Grid.Style>
{I}            <Style TargetType="Grid">
{I}                <Setter Property="Visibility" Value="Visible"/>
{I}                <Style.Triggers>
{I}                    <DataTrigger Binding="{{Binding Tag, RelativeSource={{RelativeSource Self}}}}" Value="False">
{I}                        <Setter Property="Visibility" Value="Collapsed"/>
{I}                    </DataTrigger>
{I}                </Style.Triggers>
{I}            </Style>
{I}        </Grid.Style>
{I}        <ItemsControl ItemsSource="{{Binding Game.Genres}}">
{I}            <ItemsControl.ItemsPanel>
{I}                <ItemsPanelTemplate>
{I}                    <WrapPanel Orientation="Horizontal"/>
{I}                </ItemsPanelTemplate>
{I}            </ItemsControl.ItemsPanel>
{I}            <ItemsControl.ItemTemplate>
{I}                <DataTemplate>
{I}                    <Button Content="{{Binding Name}}" Cursor="Hand" Focusable="False" Margin="0,0,8,8"
{I}                            Command="{{Binding RelativeSource={{RelativeSource AncestorType=ItemsControl}}, Path=DataContext.SetGenreFilterCommand}}"
{I}                            CommandParameter="{{Binding}}">
{I}                        <Button.Template>
{I}                            <ControlTemplate TargetType="Button">
{I}                                <Border x:Name="Pill" Background="#80000000" BorderBrush="#33FFFFFF" BorderThickness="1" CornerRadius="17" Padding="13,6,15,6">
{I}                                    <StackPanel Orientation="Horizontal">
{I}                                        <Ellipse x:Name="Dot" Width="6" Height="6" Margin="0,1,9,0" Fill="{{DynamicResource AccentIdleBrush}}" VerticalAlignment="Center"/>
{I}                                        <TextBlock Text="{{TemplateBinding Content}}" Foreground="{{DynamicResource TextBrush}}" FontSize="13" FontWeight="Medium" VerticalAlignment="Center"/>
{I}                                    </StackPanel>
{I}                                </Border>
{I}                                <ControlTemplate.Triggers>
{I}                                    <Trigger Property="IsMouseOver" Value="True">
{I}                                        <Setter TargetName="Pill" Property="BorderBrush" Value="{{DynamicResource AccentIdleBrush}}"/>
{I}                                        <Setter TargetName="Pill" Property="Background" Value="#B3000000"/>
{I}                                    </Trigger>
{I}                                    <Trigger Property="IsPressed" Value="True">
{I}                                        <Setter TargetName="Pill" Property="Background" Value="{{DynamicResource AccentIdleBrush}}"/>
{I}                                        <Setter TargetName="Dot" Property="Fill" Value="White"/>
{I}                                    </Trigger>
{I}                                </ControlTemplate.Triggers>
{I}                            </ControlTemplate>
{I}                        </Button.Template>
{I}                    </Button>
{I}                </DataTemplate>
{I}            </ItemsControl.ItemTemplate>
{I}        </ItemsControl>
{I}    </Grid>"""
    DARK_=DARK.replace('{{','{').replace('}}','}').replace('{I}',I)
    hero=f"""<!-- Hero header: darkening gradient (bottom-left, sized from the header) + logo, info, genres and buttons. -->
{I}<Grid x:Name="GridHeroLayer">
{I}    <Grid.Style>
{I}        <Style TargetType="Grid">
{I}            <Setter Property="Visibility" Value="Visible"/>
{I}            <Style.Triggers>
{I}                <DataTrigger Binding="{{Binding ElementName=ExtraMetadataLoader_VideoLoaderControl, Path=Content.SettingsModel.Settings.IsVideoPlaying, FallbackValue=False}}" Value="True">
{I}                    <Setter Property="Visibility" Value="Collapsed"/>
{I}                </DataTrigger>
{I}            </Style.Triggers>
{I}        </Style>
{I}    </Grid.Style>
{I}    <Border x:Name="HeroDarknessProbe" Width="{{DynamicResource GridDetailsHeroDarkness}}" Visibility="Collapsed"/>
{I}    <Border x:Name="HeroFadeProbe" Width="{{DynamicResource GridDetailsHeroFadeWidth}}" Visibility="Collapsed"/>
{I}    <Border x:Name="HeroButtonOpacityProbe" Width="{{DynamicResource GridDetailsHeroButtonOpacity}}" Visibility="Collapsed"/>
{DARK_}
{I}    <StackPanel x:Name="GridHeroHeader" Margin="44,0,44,38" HorizontalAlignment="Left" VerticalAlignment="Bottom" MaxWidth="900">
{I}        <Viewbox x:Name="GridHeroLogoBox" Stretch="Uniform" StretchDirection="Both" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="0,0,0,18"
{I}                 MaxWidth="{{DynamicResource GridDetailsHeroLogoWidth}}" MaxHeight="{{DynamicResource GridDetailsHeroLogoHeight}}">
{I}            {logo.strip()}
{I}        </Viewbox>
{I}        <StackPanel x:Name="GridHeroInfo" HorizontalAlignment="Left">
{I}        <StackPanel Orientation="Horizontal" Margin="0,0,0,4" HorizontalAlignment="Left" TextElement.FontWeight="Medium">
{I}            <StackPanel.LayoutTransform><ScaleTransform ScaleX="1.3" ScaleY="1.3"/></StackPanel.LayoutTransform>
{I}            {dev_border}
{I}            <TextBlock Text="·" Margin="9,4,9,0" Foreground="{{DynamicResource TextBrushDarker}}" VerticalAlignment="Center" Visibility="{{Binding ElementName=PART_ElemReleaseDate, Path=Visibility}}"/>
{I}            {rel_border}
{I}        </StackPanel>
{I}        <StackPanel Orientation="Horizontal" Margin="0,0,0,16" HorizontalAlignment="Left">
{I}            <StackPanel.LayoutTransform><ScaleTransform ScaleX="1.12" ScaleY="1.12"/></StackPanel.LayoutTransform>
{I}            {pub_border}
{I}        </StackPanel>
{I}        </StackPanel>
{I}        {genre_chips}
{I}        <StackPanel Orientation="Horizontal">
{I}            <StackPanel.Opacity>
{I}                <Binding Path="Width" ElementName="HeroButtonOpacityProbe" Converter="{{StaticResource MathConverter}}" ConverterParameter="x/100"/>
{I}            </StackPanel.Opacity>
{I}            <Grid Width="260" VerticalAlignment="Center">
{I}                {play_grid}
{I}            </Grid>
{I}            {more_grid}
{I}        </StackPanel>
{I}    </StackPanel>
{I}</Grid>

{I}"""
    anchor=re.compile(r'<Grid>\r\n\s*<Border BorderBrush="\{DynamicResource ContentBorderBrushOverlay\}"\r\n\s*BorderThickness="1"\r\n\s*CornerRadius="\{DynamicResource VideoCornerRadius\}"')
    ms=list(anchor.finditer(b)); assert len(ms)==1,len(ms)
    b=b[:ms[0].start()]+hero.replace('\r\n','\n').replace('\n',NL)+b[ms[0].start():]
    return b

if __name__=='__main__':
    d=rd('../tools/GridCopySource_DetailsViewGameOverview.xaml')  # pristine details view (grid copies must not inherit details-view-only changes)
    g=open('/tmp/grid_orig.xaml',encoding='utf-8',newline='').read()
    if 'xmlns:system=' not in g:
        i=g.index('xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"'); j=g.index('"',i+len('xmlns:x="'))+1
        g=g[:j]+NL+'                    xmlns:system="clr-namespace:System;assembly=mscorlib"'+g[j:]
    cl=classic_block(d)
    al=alt_block(cl)
    he=alt_block(cl, hero=True)
    i=g.rindex('</ResourceDictionary>')
    g=(g[:i]+NL+'    <!-- Full Details Overview hosted in Grid View (toggle: GridViewDetailsOverview). Copy of DetailsViewGameOverview with its own GridDetails* settings. -->'+NL+cl+NL+
       NL+'    <!-- Same panel with the wide layout: media spans the full width, logo sits in the background image, right column starts under it (toggle: GridDetailsLogoInBackground). -->'+NL+al+NL+NL+'    <!-- Wide layout + hero header (logo, info, genres and buttons over the background image; toggle: GridDetailsHeroHeader). -->'+NL+he+NL+g[i:])
    wr('Views/GridViewGameOverview.xaml',g)
