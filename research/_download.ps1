$ErrorActionPreference = "Continue"
$root = "C:\Users\Samuel\Documents\Mars\Watney-Protocol\research"
$log = Join-Path $root "_download-log.txt"
$ua = "Mozilla/5.0 (compatible; WatneyProtocolResearch/1.0; +local-library)"

$items = @(
  @{ Dir = "01-hydroponics-systems-engineering"; File = "Wheeler_2020_NASA-TM-20205008832_Vertical_Farming.pdf"; Url = "https://ntrs.nasa.gov/api/citations/20205008832/downloads/NASA%20TM-2020-5008832%20NASA%27s%20Contributions%20to%20Vertical%20Farming.pdf" },
  @{ Dir = "01-hydroponics-systems-engineering"; File = "Wheeler_2017_OpenAgriculture_Agriculture_for_Space.pdf"; Url = "https://www.degruyter.com/document/doi/10.1515/opag-2017-0002/pdf" },
  @{ Dir = "01-hydroponics-systems-engineering"; File = "Wheeler_2024_Frontiers_Vertical_Farming_Efficiency.pdf"; Url = "https://www.frontiersin.org/articles/10.3389/fsci.2024.1465403/pdf" },
  @{ Dir = "01-hydroponics-systems-engineering"; File = "Monje_2021_NASA_Space_Crop_Production_Goals.pdf"; Url = "https://ntrs.nasa.gov/api/citations/20210023770/downloads/Monje_ASA_SpaceCropProduction_Goals_Challenges.pdf" },
  @{ Dir = "01-hydroponics-systems-engineering"; File = "Volk_Cullingford_1992_Crop_Growth_Lunar_Farm.pdf"; Url = "https://ntrs.nasa.gov/api/citations/19930004806/downloads/19930004806.pdf" },
  @{ Dir = "01-hydroponics-systems-engineering"; File = "Wheeler_2022_NTRS_Space_Agriculture_Essay.pdf"; Url = "https://ntrs.nasa.gov/api/citations/20220003933/downloads/Space%20Agriculture%20Essay%20Rev%204.pdf" },
  @{ Dir = "01-hydroponics-systems-engineering"; File = "Stutte_2003_NASA_Autonomous_Control_Hydroponic_Chamber.pdf"; Url = "https://ntrs.nasa.gov/api/citations/20030062824/downloads/20030062824.pdf" },
  @{ Dir = "01-hydroponics-systems-engineering"; File = "CELSS_1988_NASA_Nutrient_Delivery_Workshop.pdf"; Url = "https://ntrs.nasa.gov/api/citations/19880004472/downloads/19880004472.pdf" },
  @{ Dir = "01-hydroponics-systems-engineering"; File = "Massa_2017_OpenAgriculture_VEG-01_ISS.pdf"; Url = "https://www.degruyter.com/document/doi/10.1515/opag-2017-0003/pdf" },
  @{ Dir = "01-hydroponics-systems-engineering"; File = "Lunn_2024_npjMicrogravity_Nitrogen_Accountancy_Space_Agriculture.pdf"; Url = "https://www.nature.com/articles/s41526-024-00428-x.pdf" },
  @{ Dir = "01-hydroponics-systems-engineering"; File = "FAO_2013_Greenhouse_Vegetable_Crops_i3284e.pdf"; Url = "https://www.fao.org/3/i3284e/i3284e.pdf" },
  @{ Dir = "01-hydroponics-systems-engineering"; File = "KState_Marr_Hydroponic_Systems_MF1169.pdf"; Url = "https://www.ksre.k-state.edu/historicpublications/pubs/MF1169.pdf" },
  @{ Dir = "01-hydroponics-systems-engineering"; File = "UF_IFAS_HS1274_Hydroponic_Water_Nutrient_Management.pdf"; Url = "https://edis.ifas.ufl.edu/publication/HS1274/pdf" },
  @{ Dir = "01-hydroponics-systems-engineering"; File = "VT_SPES-463_NFT_Hydroponic_Systems.pdf"; Url = "https://www.pubs.ext.vt.edu/content/dam/pubs_ext_vt_edu/SPES/spes-463/SPES-463.pdf" },
  @{ Dir = "01-hydroponics-systems-engineering"; File = "Cornell_CEA_Hydroponic_Lettuce_Handbook.pdf"; Url = "https://cpb-us-e1.wpmucdn.com/blogs.cornell.edu/dist/8/8824/files/2019/06/Cornell-CEA-Lettuce-Handbook-.pdf" },

  @{ Dir = "02-life-support-esm-reliability"; File = "Levri_2003_NASA-TM-2003-212278_ESM_Guidelines.pdf"; Url = "https://ntrs.nasa.gov/api/citations/20040021355/downloads/20040021355.pdf" },
  @{ Dir = "02-life-support-esm-reliability"; File = "Ho_2022_npjMicrogravity_Extension_of_ESM_Mars.pdf"; Url = "https://www.nature.com/articles/s41526-022-00214-7.pdf" },
  @{ Dir = "02-life-support-esm-reliability"; File = "Ewert_2022_NASA-TP-2015-218570-REV2_BVAD.pdf"; Url = "https://ntrs.nasa.gov/api/citations/20210024855/downloads/BVAD_2.15.22-final.pdf" },
  @{ Dir = "02-life-support-esm-reliability"; File = "Hanford_2004_NASA-CR-2004-208941_ALS_BVAD.pdf"; Url = "https://spacearchitect.org/pubs/NASA-CR-2004-208941.pdf" },
  @{ Dir = "02-life-support-esm-reliability"; File = "Jones_2019_ICES_High_Reliability_More_Than_Spares.pdf"; Url = "https://ntrs.nasa.gov/api/citations/20190027319/downloads/20190027319.pdf" },
  @{ Dir = "02-life-support-esm-reliability"; File = "Jones_2021_ICES_Redundancy_How_Many_Spares.pdf"; Url = "https://ntrs.nasa.gov/api/citations/20210010767/downloads/139%20Redundancy%20How%20many%20spares%20FINAL.pdf" },
  @{ Dir = "02-life-support-esm-reliability"; File = "Lange_2012_Reliability_Impacts_Life_Support_Architecture.pdf"; Url = "https://ntrs.nasa.gov/api/citations/20120006481/downloads/20120006481.pdf" },
  @{ Dir = "02-life-support-esm-reliability"; File = "Gondolph_2007_Foods_Mars_ESM_Seed_Processor.pdf"; Url = "https://ntrs.nasa.gov/api/citations/20070031842/downloads/20070031842.pdf" },
  @{ Dir = "02-life-support-esm-reliability"; File = "Zeidler_2020_CEAS_Crop_Cultivation_ESM.pdf"; Url = "https://link.springer.com/content/pdf/10.1007/s12567-020-00317-5.pdf" },

  @{ Dir = "03-nasa-colonization-architecture"; File = "Drake_2009_NASA-SP-2009-566_DRA5.pdf"; Url = "https://ntrs.nasa.gov/api/citations/20090012109/downloads/20090012109.pdf" },
  @{ Dir = "03-nasa-colonization-architecture"; File = "Drake_2008_DRA5_Executive_Summary.pdf"; Url = "https://ntrs.nasa.gov/api/citations/20090010571/downloads/20090010571.pdf" },
  @{ Dir = "03-nasa-colonization-architecture"; File = "Drake_2010_IEEE_DRA5_Summary_Paper.pdf"; Url = "https://ntrs.nasa.gov/api/citations/20090040343/downloads/20090040343.pdf" },
  @{ Dir = "03-nasa-colonization-architecture"; File = "Hoffman_Kaplan_1997_NASA-SP-6107_Mars_Reference_Mission.pdf"; Url = "https://ntrs.nasa.gov/api/citations/19980037039/downloads/19980037039_Update.pdf" },
  @{ Dir = "03-nasa-colonization-architecture"; File = "MEPAG_2020_Mars_Science_Goals.pdf"; Url = "https://www.lpi.usra.edu/mepag/about/MEPAGGoals_2020_MainText_Final.pdf" },
  @{ Dir = "03-nasa-colonization-architecture"; File = "MEPAG_2020_Goals_Hierarchical_Summary.pdf"; Url = "https://www.lpi.usra.edu/mepag/reports/reports/MEPAGGoals_2020_Summary_Final.pdf" },
  @{ Dir = "03-nasa-colonization-architecture"; File = "NASA_Moon_to_Mars_Architecture_Definition_Document.pdf"; Url = "https://www.nasa.gov/wp-content/uploads/2024/01/rev-b-add-final-release-2024-1-12.pdf" },

  @{ Dir = "04-mars-regolith-simulants-chemistry"; File = "Cannon_2019_Icarus_MGS-1_Mars_Global_Simulant.pdf"; Url = "https://cdn.shopify.com/s/files/1/0398/9268/0862/files/Cannon_MGS-1c.pdf?v=1593618500" },
  @{ Dir = "04-mars-regolith-simulants-chemistry"; File = "Cannon_2021_MGS-1_Fact_Sheet.pdf"; Url = "https://cdn.shopify.com/s/files/1/0398/9268/0862/files/mgs-1-spec-sheet-Nov2021.pdf?v=1637075679" },
  @{ Dir = "04-mars-regolith-simulants-chemistry"; File = "Hecht_2009_LPSC_Perchlorate_Martian_Soil.pdf"; Url = "https://www.lpi.usra.edu/meetings/lpsc2009/pdf/2420.pdf" },
  @{ Dir = "04-mars-regolith-simulants-chemistry"; File = "Allen_1998_LPSC_JSC_Mars-1_Simulant.pdf"; Url = "https://www.lpi.usra.edu/meetings/LPSC98/pdf/1690.pdf" },
  @{ Dir = "04-mars-regolith-simulants-chemistry"; File = "Peters_2008_LPSC_Mojave_Mars_Simulant.pdf"; Url = "https://www.lpi.usra.edu/meetings/lpsc2008/pdf/1779.pdf" },

  @{ Dir = "05-mars-geology-surveys"; File = "Tanaka_2014_USGS-SIM-3292_Geologic_Map_of_Mars_Pamphlet.pdf"; Url = "https://pubs.usgs.gov/sim/3292/pdf/sim3292_pamphlet.pdf" },
  @{ Dir = "05-mars-geology-surveys"; File = "Tanaka_2014_USGS-SIM-3292_Geologic_Map_Sheet.pdf"; Url = "https://pubs.usgs.gov/sim/3292/pdf/sim3292_map.pdf" },
  @{ Dir = "05-mars-geology-surveys"; File = "Tanaka_2014_USGS-SIM-3292_Description_of_Map_Units.pdf"; Url = "https://pubs.usgs.gov/sim/3292/pdf/sim3292_dmu_with_locality_images.pdf" },
  @{ Dir = "05-mars-geology-surveys"; File = "Ehlmann_Edwards_2014_Mineralogy_of_the_Martian_Surface.pdf"; Url = "https://web.gps.caltech.edu/classes/ge140a/Stable_Isotope_W19/Problem_Sets_files/Ehlmann%20%26%20Edwards%202014.pdf" },
  @{ Dir = "05-mars-geology-surveys"; File = "Piqueux_2019_GRL_Widespread_Shallow_Water_Ice.pdf"; Url = "https://agupubs.onlinelibrary.wiley.com/doi/pdfdirect/10.1029/2019GL083947" },
  @{ Dir = "05-mars-geology-surveys"; File = "Smith_2001_Science_MOLA_Global_Topography.pdf"; Url = "https://www.science.org/doi/pdf/10.1126/science.1059412" }
)

"Download started $(Get-Date -Format o)" | Set-Content -Path $log

foreach ($item in $items) {
  $out = Join-Path $root (Join-Path $item.Dir $item.File)
  $dir = Split-Path $out -Parent
  if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
  Write-Output "GET $($item.File)"
  & curl.exe -L --fail --retry 2 --retry-delay 2 --connect-timeout 30 --max-time 180 -A $ua -o $out -- $item.Url
  $code = $LASTEXITCODE
  $size = 0
  if (Test-Path $out) { $size = (Get-Item $out).Length }
  $line = "exit=$code size=$size file=$($item.File) url=$($item.Url)"
  Add-Content -Path $log -Value $line
  Write-Output $line
  if ($size -lt 4000 -and (Test-Path $out)) {
    Add-Content -Path $log -Value "WARN small file, may be HTML error page: $($item.File)"
  }
}

"Download finished $(Get-Date -Format o)" | Add-Content -Path $log
Write-Output "DONE. Log: $log"
