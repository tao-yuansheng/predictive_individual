# Feature Descriptions — STATS19 2024 Modelling Dataset

**Source**: `outputs/train.parquet`  |  **Total columns**: 65  |  **Model features**: 62  |  **Non-feature**: 2 (`collision_index`, `date`)  |  **Target**: 1 (`collision_severity`)

**Type key**: `num`=numeric continuous  |  `cat`=categorical (ordinal-encoded for modelling)  |  `bin`=binary 0/1 indicator  |  `int`=integer  |  `date`=datetime  |  `string`=identifier

| # | Column | Role | Source | Type | Description |
|---|---|---|---|---|---|
| 1 | `collision_index` | Identifier | Collisions | string | Unique collision reference number; not a model feature |
| 2 | `date` | Split key | Collisions | date | Collision date; used for chronological train/val/test split only; not a model feature |
| 3 | `collision_severity` | Target | Collisions | int | Collision severity: 1=Fatal, 2=Serious, 3=Slight (remapped to 0/1/2 for XGBoost/LightGBM) |
| 4 | `hour_of_day` | Feature | Engineered | int | Hour of collision (0-23); extracted from raw time string; night hours 0-5 have 3× higher Fatal rate than PM peak |
| 5 | `is_night` | Feature | Engineered | bin | Binary flag: 1 if hour_of_day ∈ {22, 23, 0, 1, 2, 3, 4, 5}; night Fatal rate = 3.3% vs 1.5% overall (2.2× uplift) |
| 6 | `day_of_week` | Feature | Engineered | int | Day of week (0=Monday to 6=Sunday); extracted from date; captures weekend vs weekday collision patterns |
| 7 | `is_weekend` | Feature | Engineered | bin | Binary flag: 1 if day_of_week ≥ 5 (Saturday or Sunday); weekend Fatal rate = 1.4× baseline |
| 8 | `month` | Feature | Engineered | int | Month of year (1-12); extracted from date; captures seasonal effects (winter ice/darkness vs summer) |
| 9 | `first_road_class` | Feature | Collisions | cat | Road class of primary road: 1=Motorway, 2=A(M), 3=A-road, 4=B-road, 5=C-road, 6=Unclassified |
| 10 | `second_road_class` | Feature | Collisions | cat | Road class of secondary road at junction; NaN (~11%) for single-road collisions |
| 11 | `second_road_class_is_nan` | Feature | Engineered | bin | Binary indicator: 1 if no secondary road exists at collision location (10.7% missing); structural absence — single-road collision, not data error |
| 12 | `road_type` | Feature | Collisions | cat | Road type: 1=Roundabout, 2=One-way street, 3=Dual carriageway, 6=Single carriageway, 7=Slip road |
| 13 | `speed_limit` | Feature | Collisions | num | Posted speed limit (mph); strongest numeric Fatal predictor (Fatal mean 47 mph vs Slight 35 mph) |
| 14 | `is_high_speed` | Feature | Engineered | bin | Binary flag: 1 if speed_limit ≥ 60 mph; high-speed Fatal rate = 5.8% vs 1.5% overall (3.8× uplift) |
| 15 | `trunk_road_flag` | Feature | Collisions | cat | Whether road is a trunk road: 1=Yes, 2=No |
| 16 | `urban_or_rural_area` | Feature | Collisions | cat | Area classification: 1=Urban, 2=Rural; code 3 (3 occurrences) remapped to 2; strong Fatal predictor |
| 17 | `police_force` | Feature | Collisions | cat | Police force area code (45 unique areas); geographic proxy for road network and traffic characteristics |
| 18 | `junction_detail` | Feature | Collisions | cat | Junction type: 0=Not at junction, 1=Roundabout, 3=T-junction, 5=Slip road, 6=Crossroads, 7=More than 4 arms |
| 19 | `junction_control` | Feature | Collisions | cat | Traffic control at junction: 1=Auto signal, 2=Manual signal, 4=Give way, 3=Stop sign; NaN (~42%) if not at a junction |
| 20 | `junction_control_is_nan` | Feature | Engineered | bin | Binary indicator: 1 if not at a controlled junction (junction_control missing); non-junction roads have higher Fatal rate (2.3% vs 0.9%) |
| 21 | `pedestrian_crossing` | Feature | Collisions | cat | Pedestrian crossing facility within 50m: 0=None, 1=Zebra, 4=Pelican/Puffin/Toucan/Pegasus, 5=Crossing within 50m |
| 22 | `light_conditions` | Feature | Collisions | cat | Lighting at time of collision: 1=Daylight, 4=Darkness-lights lit, 5=Darkness-lights unlit, 6=Darkness-no lighting |
| 23 | `weather_conditions` | Feature | Collisions | cat | Weather: 1=Fine, 2=Raining, 3=Snowing, 4=Fine+high winds, 5=Raining+high winds, 6=Fog/mist, 7=Other, 8=Unknown |
| 24 | `road_surface_conditions` | Feature | Collisions | cat | Road surface: 1=Dry, 2=Wet/Damp, 3=Snow, 4=Frost/Ice, 5=Flood over 3cm, 6=Oil/Diesel, 7=Mud |
| 25 | `carriageway_hazards` | Feature | Collisions | cat | Obstacles on carriageway: 0=None, 1=Vehicle load in road, 2=Other object, 3=Previous accident, 5=Animal, 6=Pedestrian in road |
| 26 | `special_conditions_at_site` | Feature | Collisions | cat | Special site conditions: road works, oil spill, loose chippings, etc.; NaN (~58%) means no special conditions |
| 27 | `special_conditions_at_site_is_nan` | Feature | Engineered | bin | Binary indicator: 1 if no special conditions at site (structural absence, not random missingness) |
| 28 | `veh_count` | Feature | Vehicles | num | Total number of vehicles involved in the collision |
| 29 | `veh_type_mode` | Feature | Vehicles | cat | Modal vehicle type: 1=Pedal cycle, 9=Car, 10=Minibus, 11=Bus/coach, 21=Van, 22=HGV, 97=Motorcycle; modal across all vehicles |
| 30 | `veh_manoeuvre_mode` | Feature | Vehicles | cat | Modal vehicle manoeuvre before collision: 9=Going ahead, 18=Turning right, 17=Turning left, 7=Overtaking, 1=Reversing |
| 31 | `veh_driver_age_mean` | Feature | Vehicles | num | Mean age of all drivers/riders across vehicles (years); Fatal mean 44.6 vs non-Fatal 41.1 |
| 32 | `veh_engine_cc_mean` | Feature | Vehicles | num | Mean engine capacity across vehicles (cc); 0 or NaN (~19%) for electric/alternative-fuel vehicles |
| 33 | `veh_engine_cc_mean_is_nan` | Feature | Engineered | bin | Binary indicator: 1 if engine capacity unknown (electric or unrecorded); electric vehicles tend to have lower Fatal rate |
| 34 | `veh_vehicle_age_mean` | Feature | Vehicles | num | Mean age of vehicles in collision (years); ~17% missing; older vehicles have less crashworthiness technology |
| 35 | `veh_driver_imd_mean` | Feature | Vehicles | num | Mean Index of Multiple Deprivation (IMD) score for drivers; lower = more deprived area; ~10% missing |
| 36 | `veh_driver_imd_mean_is_nan` | Feature | Engineered | bin | Binary indicator: 1 if driver IMD unknown (no geocoded home address available) |
| 37 | `veh_propulsion_mode` | Feature | Vehicles | cat | Modal propulsion type: 1=Petrol, 2=Diesel, 3=Electric, 6=Petrol/electric hybrid, 7=Gas/petrol bi-fuel; ~17% missing |
| 38 | `veh_any_skid` | Feature | Vehicles | num | Any vehicle skidded or overturned in collision (1=Yes, 0=No); any-flag aggregated across all vehicles |
| 39 | `veh_any_hit_incarriageway` | Feature | Vehicles | num | Any vehicle hit an object within the carriageway (1=Yes, 0=No) |
| 40 | `veh_any_left_carriageway` | Feature | Vehicles | num | Any vehicle left the carriageway (1=Yes, 0=No); top-2 XGBoost feature by gain |
| 41 | `veh_any_hit_offcarriageway` | Feature | Vehicles | num | Any vehicle hit an object off the carriageway, e.g. tree, wall (1=Yes, 0=No) |
| 42 | `veh_any_lhd` | Feature | Vehicles | num | All vehicles are left-hand drive (modal = 1); near-zero variance; flag for unusual vehicle configurations |
| 43 | `veh_any_escooter` | Feature | Vehicles | num | Any e-scooter involved in collision (1=Yes, 0=No); distinct STATS19 vehicle category from 2022 onwards |
| 44 | `veh_max_towing` | Feature | Vehicles | cat | Maximum towing weight band across vehicles: 0=Not towing; codes 1-7 indicate increasing towing weights |
| 45 | `veh_dir_from_mode` | Feature | Vehicles | cat | Modal direction of travel before collision: 1=N, 2=NE, 3=E, 4=SE, 5=S, 6=SW, 7=W, 8=NW, 9=Unknown |
| 46 | `veh_dir_to_mode` | Feature | Vehicles | cat | Modal direction of travel after collision (same compass encoding as veh_dir_from_mode) |
| 47 | `veh_driver_distance_mode` | Feature | Vehicles | cat | Modal annual driving distance band: 1=<1000mi, 2=1000-3000mi, 3=3000-5000mi, 4=5000-7500mi, 5=7500-10000mi, 6=10000-15000mi, 7=>=15000mi |
| 48 | `veh_journey_purpose_mode` | Feature | Vehicles | cat | Modal journey purpose: 1=Work, 2=Commute, 3=Taking pupil to school, 4=Pupil travelling, 5=Other, 6=Not employed |
| 49 | `veh_impact_mode` | Feature | Vehicles | cat | Modal first point of impact on vehicle: 0=No impact, 1=Front, 2=Back, 3=Offside, 4=Nearside |
| 50 | `veh_junction_loc_mode` | Feature | Vehicles | cat | Modal vehicle location at junction: 1=Approaching, 2=Cleared junction, 3=In middle of junction, 4=Entering roundabout |
| 51 | `veh_restricted_lane_mode` | Feature | Vehicles | cat | Modal restricted lane involvement: 0=None, 1=Bus lane, 4=Cycle lane, 5=Tram lane, 8=Clearway, 9=Other |
| 52 | `cas_n_drivers` | Feature | Casualties | num | Number of driver/rider casualties in the collision |
| 53 | `cas_n_passengers` | Feature | Casualties | num | Number of passenger casualties in the collision |
| 54 | `cas_n_pedestrians` | Feature | Casualties | num | Number of pedestrian casualties; top-5 XGBoost feature by gain |
| 55 | `cas_has_pedestrian` | Feature | Engineered | bin | Binary flag: 1 if cas_n_pedestrians > 0; pedestrian-involved Fatal rate = 2.3% vs 1.5% overall (1.5× uplift) |
| 56 | `cas_age_min` | Feature | Casualties | num | Age of youngest casualty (years); Fatal mean 43 vs non-Fatal 37; ~1.5% missing |
| 57 | `cas_age_min_is_nan` | Feature | Engineered | bin | Binary indicator: 1 if casualty age unrecorded; when 1, Fatal rate = 0% — strongest missingness signal in dataset |
| 58 | `cas_age_mean` | Feature | Casualties | num | Mean age of all casualties (years); top RF impurity feature |
| 59 | `cas_imd_mean` | Feature | Casualties | num | Mean Index of Multiple Deprivation (IMD) score for casualties (lower = more deprived); ~12% missing |
| 60 | `cas_imd_mean_is_nan` | Feature | Engineered | bin | Binary indicator: 1 if casualty IMD unknown; when 1, Fatal rate = 2.1% (above average 1.5%) |
| 61 | `cas_type_mode` | Feature | Casualties | cat | Modal casualty type: 1=Driver/rider, 2=Passenger, 3=Pedestrian; top XGBoost gain feature |
| 62 | `cas_any_car_passenger` | Feature | Casualties | num | Any car passenger among casualties (1=Yes, 0=No) |
| 63 | `cas_distance_mode` | Feature | Casualties | cat | Modal annual distance walked/cycled by pedestrian/cyclist casualties (band code); ~12% missing |
| 64 | `cas_ped_location_mode` | Feature | Casualties | cat | Modal pedestrian location at collision point (on crossing, in zig-zag zone, on footpath, etc.); NaN if no pedestrian casualties |
| 65 | `cas_ped_movement_mode` | Feature | Casualties | cat | Modal pedestrian movement direction (crossing from nearside, from offside, walking along road, etc.); NaN if no pedestrian casualties |

---

## Dropped columns (removed in `02_preparation.ipynb` Section 7.5d)

| Column | Reason |
|---|---|
| `location_easting_osgr` | Raw grid reference integer; not meaningful as a feature |
| `location_northing_osgr` | Raw grid reference integer |
| `longitude` | Geographic coordinate; risk of geo-overfitting; excluded by decision |
| `latitude` | Geographic coordinate; excluded by decision |
| `first_road_number` | Road reference number — arbitrary integer (e.g. A40 = 40) |
| `second_road_number` | Road reference number — arbitrary integer |
| `local_authority_ons_district` | 351 unique string codes — too high cardinality |
| `local_authority_highway` | 208 unique string codes — high-cardinality geographic identifier |
| `local_authority_highway_current` | 207 unique string codes — high-cardinality geographic identifier |
| `time` | Raw HH:MM string — replaced by `hour_of_day` |
| `did_police_officer_attend_scene_of_accident` | Near-leakage: police attendance is determined by collision severity, not a prior predictor; ablation showed contribution = −0.001 (effectively zero) |
| `cas_count` | Perfect linear combination: `cas_count = cas_n_drivers + cas_n_passengers + cas_n_pedestrians`; removed to eliminate redundancy |
| `cas_any_bus_passenger` | 99.9% zeros in 2024 data — near-zero variance; no discriminative signal |
| `cas_any_road_worker` | 100% zeros in 2024 data — zero variance; all-zero column provides no information |

## Removed _is_nan indicators (base columns retained; indicators not generated)

| Indicator | Reason |
|---|---|
| `veh_vehicle_age_mean_is_nan` | r = 0.998 with `veh_engine_cc_mean_is_nan` — captures the same set of records (electric/unregistered vehicles); redundant; not generated in Section 7.5c |
| `veh_propulsion_mode_is_nan` | r = 0.998 with `veh_engine_cc_mean_is_nan` — same vehicles; redundant; not generated in Section 7.5c |

*Note: `veh_vehicle_age_mean` and `veh_propulsion_mode` themselves remain as model features (rows 34 and 37); only their missingness indicators were removed.*

## Set-aside columns (deliberately excluded from study)

| Column | Reason |
|---|---|
| `sex_of_driver` | Mode across multi-vehicle collisions is semantically arbitrary |
| `age_band_of_driver` | Redundant with `veh_driver_age_mean` (continuous) |
| `sex_of_casualty` | Mode across multi-casualty collisions is semantically arbitrary |
| `age_band_of_casualty` | Redundant with `cas_age_min`, `cas_age_mean` (continuous) |

## Leakage columns (confirmed excluded)

| Column | Reason |
|---|---|
| `casualty_severity` | Deterministic: collision_severity = min(casualty_severity) per collision |
| `number_of_casualties` | Recorded after collision outcome is known |
| `number_of_vehicles` | Recorded after collision outcome is known |
| `enhanced_severity_collision` | DfT-derived adjusted severity — function of target |
| `collision_injury_based` | DfT-derived — function of target |
| `collision_adjusted_severity_serious` | DfT statistical model probability score — derived from target |
| `collision_adjusted_severity_slight` | DfT statistical model probability score — derived from target |
