import * as React from 'react';
import { Button, Checkbox, FormControlLabel, Stack, Typography } from '@mui/material';
import { FeatureGroup, MapContainer, Marker, TileLayer } from 'react-leaflet';
import { LatLngExpression } from 'leaflet';
import { checkApiResponse2 } from '../../../Utilities/util';
import { Qso } from '../../../../@types/QsoTypes';
import * as L from 'leaflet';
import 'leaflet.geodesic'; // Import the plugin
import { DatePicker, DateValidationError, PickerChangeHandlerContext } from '@mui/x-date-pickers';
import dayjs, { Dayjs } from 'dayjs';
import waterMarkControl from './HlMapWaterMark';
import HlModal2 from '../../../Common/HlModal';
import { useMessageQueue } from '../../../MessageContext';

const attribution = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';

interface QsoMarker {
    callsign: string;
    position: number[];
}

const options = {
    weight: 2,
    opacity: 0.90,
    color: 'blue',
    steps: 8,
    wrap: false,
    smoothFactor: 2
};

// bound from this project https://github.com/pointhi/leaflet-color-markers
const greenIcon = new L.Icon({
    iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-green.png',
    shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/0.7.7/images/marker-shadow.png',
    iconSize: [25, 41],
    iconAnchor: [12, 41],
    popupAnchor: [1, -34],
    shadowSize: [41, 41]
});

export default function HuntMapMenu() {
    const { addMessage } = useMessageQueue();
    const [open, setOpen] = React.useState(false);
    const [homePosition, setHomePosition] = React.useState<LatLngExpression>([0.0, 0.0]);
    const [markers, setMarkers] = React.useState<QsoMarker[]>([]);
    const [qsoCount, setQsoCount] = React.useState(0);
    const mapRef = React.useRef(null);
    const featureGroupRef = React.useRef(null);
    const [showCalls, setShowCalls] = React.useState(false);
    const [selectedDate, setSelectedDate] = React.useState<Dayjs | null>(dayjs());
    const [watermarkAdded, setWaterMarkAdded] = React.useState(false);

    const handleOpen = () => {
        getHomePosition();
        getQsoMarkers(selectedDate);
        setOpen(true);
    }

    const handleClose = () => {
        setMarkers([]);
        clearMarkerLayer();
        setOpen(false);
        setWaterMarkAdded(false);
    }

    // this is the only way to get shit drawn of this fuck ass map
    React.useEffect(() => {
        console.log('effected markers', markers, featureGroupRef.current, mapRef.current);
        renderMapStuff();
    }, [showCalls]);

    function getHomePosition() {
        // get home QTH as LL
        const x = window.pywebview.api.get_user_config_val('my_grid6');
        x.then(async (r: string) => {
            const x = checkApiResponse2(r, addMessage);
            if (x.success) {
                const home_grid = x.val;
                // console.log('home grid', home_grid);
                const grid = await window.pywebview.api.grid_to_ll(home_grid);
                const gridObj = checkApiResponse2(grid, addMessage);
                // console.log('grid', gridObj, gridObj['latitude'], gridObj['longitude']);
                const lat = parseFloat(gridObj['latitude']);
                let lon = parseFloat(gridObj['longitude']);

                // all our Lon need to in range [0..360] and not [-180..180]
                // b/c the map is continual, this keeps markers in expected 
                // places when crossing the antimeridian 
                lon = L.Util.wrapNum(lon, [0, 360], true);

                console.log('home ll', lat, lon);
                setHomePosition([lat, lon]);
            }
        });
    }

    async function convertToMarkers(qsos: Qso[]) {
        const res = qsos.map(async (qso) => {
            const call = qso.call;
            const grid = qso.gridsquare;
            const res = await window.pywebview.api.grid_to_ll(grid);
            const gridObj = checkApiResponse2(res, addMessage);
            const lat = parseFloat(gridObj['latitude']);
            let lon = parseFloat(gridObj['longitude']);
            //console.log('marker', call, lat, lon);
            lon = L.Util.wrapNum(lon, [0, 360], true);
            return { callsign: call, position: [lat, lon] };
        });

        return Promise.all(res);
    }

    function getQsoMarkers(dt: dayjs.Dayjs | null) {
        if (window.pywebview === undefined || window.pywebview.api === undefined)
            return;

        // toISOString converts it to UTC. api must convert back to local
        const d = dt?.toISOString();

        window.pywebview.api.get_daily_qsos(d)
            .then(async (q: string) => {
                const x = checkApiResponse2(q, addMessage);
                if (x.success) {
                    // console.log('qsos', x.qsos);
                    const t = JSON.parse(x.qsos) as Qso[];
                    const newMarkers = await convertToMarkers(t);
                    // console.log('newMarkers', newMarkers, newMarkers.length);
                    // console.log('newMarkers', newMarkers.length);
                    setQsoCount(newMarkers.length);
                    setMarkers(newMarkers);
                } else {
                    console.log('newMarkers failed');
                    setMarkers([]);
                    setQsoCount(0);
                }
            });
    }

    function renderMapStuff(): void {
        clearMarkerLayer();

        if (mapRef.current && !watermarkAdded) {
            waterMarkControl().addTo(mapRef.current);
            setWaterMarkAdded(true);
        }

        markers.forEach(m => {
            const ll = L.latLng(m.position[0], m.position[1]);
            let dx = ll;
            L.marker(dx)
                .addTo(featureGroupRef.current!)
                .bindTooltip(m.callsign, { permanent: showCalls });

            // render a copy of the marker for the infinite scrolling map
            // getting points rendered correctly for a US based qso hunt map

            dx = L.latLng([ll.lat, ll.lng + 360]);
            L.marker(dx)
                .addTo(featureGroupRef.current!)
                .bindTooltip(m.callsign, { permanent: showCalls });

            dx = L.latLng([ll.lat, ll.lng - 360]);
            L.marker(dx)
                .addTo(featureGroupRef.current!)
                .bindTooltip(m.callsign, { permanent: showCalls });

            // last update of dx var is to render line. 
            new L.Geodesic([homePosition, dx], options)
                .addTo(featureGroupRef.current!);
        });

        // force refresh
        if (mapRef.current) {
            (mapRef.current! as L.Map).invalidateSize();
        }
    }

    function clearMarkerLayer() {
        console.log('clearMarkerLayer', featureGroupRef.current, mapRef.current);

        if (featureGroupRef.current) {
            (featureGroupRef.current as L.FeatureGroup).clearLayers();
        }
    }

    React.useEffect(() => {
        // markers were updated, so we need to render them on the map
        if (mapRef.current) {
            (mapRef.current! as L.Map).setView(homePosition, 4);
            renderMapStuff();
        }
    }, [markers]);

    const handleDateChange = React.useCallback(
        (newValue: Dayjs | null, _context: PickerChangeHandlerContext<DateValidationError>) => {
            console.log('setting date', newValue);

            console.log('handleDateChange', newValue);
            setSelectedDate(newValue);
            getQsoMarkers(newValue);
            
            // if (context.validationError == null) {
            //     console.log('Valid date selected:', newValue?.format('YYYY-MM-DD'));
            // }
        },
        [featureGroupRef, mapRef, homePosition, watermarkAdded, showCalls, markers]
    );

    return (
        <>
            <Button onClick={handleOpen} color='inherit' >
                Map
            </Button>
            <HlModal2
                aria-labelledby="unstyled-modal-title"
                aria-describedby="unstyled-modal-description"
                isOpen={open}
                onClose={handleClose}
                title='Daily Hunt Map'
                id='huntmap'
                contentStyle={{ width: '1050px' }}
            >
                <div style={{ display: 'flex', flexDirection: 'row' }}>
                    <div style={{ margin: '2px', width: '100%', fontSize: '0.9rem' }}>
                        This map shows hunts for a given day. These QSOs shown are logged during your local day, not UTC day.
                        <br />
                        After changing the date, click <code>Show QSOs</code> button.
                    </div>
                </div>

                <Stack marginY={'5px'} direction={'row'} gap={3} justifyContent={'center'} alignItems={'center'}>
                    <DatePicker
                        label="Select Date"
                        value={selectedDate}
                        onChange={handleDateChange} />
                    <FormControlLabel
                        label="Show Calls"
                        control={<Checkbox checked={showCalls} onChange={(e) => setShowCalls(e.target.checked)} />}
                    />
                    <Typography component="span">
                        <small>{qsoCount} QSOs on {selectedDate?.format('YYYY-MM-DD')}</small>
                    </Typography>
                </Stack>

                {/* Make sure you set the height and width of the map container otherwise the map won't show */}
                <MapContainer
                    center={homePosition}
                    zoom={4}
                    ref={mapRef}
                    style={{ width: "1000px", height: "750px" }}>
                    <TileLayer
                        attribution={attribution}
                        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                    />
                    {open && (
                        <>
                            <Marker icon={greenIcon} position={homePosition} />
                        </>
                    )}
                    <FeatureGroup ref={featureGroupRef}>
                    </FeatureGroup>
                </MapContainer>
            </HlModal2>
        </>
    );
}
