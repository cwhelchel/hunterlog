/* eslint-disable @typescript-eslint/no-unused-vars */
import * as React from 'react';
import { Backdrop, Badge, CircularProgress, alpha, keyframes } from '@mui/material';
import { DataGrid, GridColDef, GridValueGetterParams, GridSortModel, GridSortDirection, GridCellParams, GridRowClassNameParams, GridToolbarContainer, GridToolbarDensitySelector, GridToolbarColumnsButton, GridToolbarQuickFilter, GridPaginationModel, GridActionsCellItem, GridInputRowSelectionModel, GridDensity, GridState, GridRowParams, GridColumnVisibilityModel, GridCallbackDetails } from '@mui/x-data-grid';
import VisibilityIcon from '@mui/icons-material/Visibility';
import VisibilityOffIcon from '@mui/icons-material/VisibilityOff';

import './SpotViewer.scss'
import { useAppContext } from '../AppContext';

import { SpotRow } from '../../@types/Spots';
import { Park } from '../../@types/Parks';
import { Qso } from '../../@types/QsoTypes';
import ProgramIcon from '../Icons/ProgramIcon';
import HuntedCheckbox from './HuntedCheckbox';
import CallToolTip from './CallTooltip';
import FreqButton from './FreqButton';
import ScanButton from './ScanButton';
import SpotCommentsButton from './SpotComments';
import SpotTimeCell from './SpotTime';
import { checkApiResponse2 } from '../Utilities/util';
import { useMessageQueue } from '../MessageContext';

//import debounce from 'lodash/debounce';



// this needs to be moved outside of the grid's rendering function (e.g. SpotViewer())
// to fix the quick filter losing focus bug and to have the new ScanButton work
// properly
function CustomToolbar() {
    return (
        <GridToolbarContainer>
            <GridToolbarColumnsButton />
            <GridToolbarDensitySelector />
            <GridToolbarQuickFilter />
            <ScanButton />
        </GridToolbarContainer>
    );
}


const columns: GridColDef[] = [
    // { field: 'spotId', headerName: 'ID', width: 70 },
    {
        field: 'activator', headerName: 'Activator', width: 130,
        renderCell: (params: GridCellParams) => (
            <CallToolTip callsign={params.row.activator} op_hunts={params.row.op_hunts} />
        ),
    },
    {
        field: 'spotTime',
        headerName: 'Time',
        width: 100,
        type: 'dateTime',
        valueGetter: (params: GridValueGetterParams) => {
            return new Date(params.row.spotTime);
        },
        renderCell: (x) => {
            return (
                <SpotTimeCell dateTimeObj={x.row.spotTime} />
            );
        }
    },
    {
        field: 'frequency', headerName: 'Freq', width: 100, type: 'number',
        renderCell: (x) => {
            return (
                <FreqButton activator={x.row.activator} frequency={x.row.frequency} mode={x.row.mode} />
            );
        }
    },
    { field: 'mode', headerName: 'Mode', width: 100 },
    {
        field: 'locationDesc', headerName: 'Loc', width: 150,
        renderCell: (x) => {
            function getContent() {
                return (
                    <>{x.row.loc_hunts} / {x.row.loc_total} </>
                )
            };

            function trimLongLocation(loc: string) {
                if (loc.includes(',')) {
                    const res = loc.split(',');
                    return `${res[0]}, + ${res.length - 1}`;
                } else {
                    return loc;
                }
            }

            const trimmed = trimLongLocation(x.row.locationDesc);
            return (
                <>
                    {x.row.loc_hunts > 0 && (
                        <Badge
                            badgeContent={getContent()}
                            color="secondary"
                            anchorOrigin={{
                                vertical: 'top',
                                horizontal: 'right',
                            }}>
                            <span id="locationDesc">{trimmed}</span>
                        </Badge>
                    )}
                    {x.row.loc_hunts == 0 && (
                        // a pota row but 0 hunts at loc
                        <span id="locationDesc">{trimmed}</span>
                    )}
                    {x.row.loc_hunts === null && (
                        // other programs rows or multi loc pota rows
                        <span id="locationDesc">{trimmed}</span>
                    )}
                </>
            )
        }
    },
    {
        field: 'reference', headerName: 'Reference', width: 400,
        renderCell: (x) => {
            return (
                <Badge
                    badgeContent={x.row.park_hunts}
                    color="secondary"
                    max={999}
                    anchorOrigin={{
                        vertical: 'top',
                        horizontal: 'left',
                    }}>
                    <span id="parkName">{x.row.reference} - {x.row.name}</span>
                </Badge>
            )
        }
    },
    {
        field: 'spotOrig', headerName: 'Spot', width: 370,
        // do this to have a popup for all spots comments
        renderCell: (x) => {
            return (
                <SpotCommentsButton spotId={x.row.spotId} spotter={x.row.spotter} comments={x.row.comments} />
            )
        }
    },
    {
        field: 'count', headerName: '', width: 75,
        renderCell: (x) => {
            return <>
                {/* here respotCount is set making it look like history button */}
                <SpotCommentsButton spotId={x.row.spotId} respotCount={x.row.count} />
            </>
        }
    },
    {
        field: 'hunted', headerName: 'Hunted', width: 100,
        renderCell: (x) => {
            return (
                <HuntedCheckbox hunted={x.row.hunted} hunted_bands={x.row.hunted_bands} />
            )
        }
    },
    {
        field: 'sig', headerName: 'SIG', width: 100,
        renderCell: (x) => {
            return <>
                <ProgramIcon sig={x.row.spot_source} />
                <span id="sig">{x.row.spot_source}</span>
            </>
        }
    }
];


const rows: SpotRow[] = [];


const currentSortFilter = { field: 'spotTime', sort: 'desc' as GridSortDirection };
const currentPageFilter = { pageSize: 25, page: 0, };

const HL_COL_VISIBILITY_KEY = 'MUI_DATAGRID_COLUMN_VISIBILITY';
const HL_GRID_DENSITY_KEY = 'DATA_GRID_DENSITY';

export default function SpotViewer() {
    const [spots, setSpots] = React.useState(rows)
    const [sortModel, setSortModel] = React.useState<GridSortModel>([currentSortFilter]);
    const [pageModel, setPaginationModel] = React.useState<GridPaginationModel>(currentPageFilter);
    const [rowSelectionModel, setRowSelectionModel] = React.useState<GridInputRowSelectionModel>([]);
    const [backdropOpen, setBackdropOpen] = React.useState(false);
    const { contextData, setData } = useAppContext();
    const { addMessage } = useMessageQueue();
    const [density, setDensity] = React.useState<GridDensity>(() => {
        const storedDensity = localStorage.getItem(HL_GRID_DENSITY_KEY) as GridDensity;
        return storedDensity || 'standard';
    });
    const [columnVisibilityModel, setColumnVisibilityModel] =
        React.useState<GridColumnVisibilityModel>(() => {
            const saved = localStorage.getItem(HL_COL_VISIBILITY_KEY);
            return saved ? JSON.parse(saved) : {};
        });

    // Stack of rows clicked since the last flush
    // const stackRef = React.useRef<SpotRow[]>([]);

    const handleStateChange = (state: GridState) => {
        // console.log('Grid state changed:', state);

        // in newer versions of datagrid there's a onDensityChange. we dont 
        // have that here so this will be called on any state change and we have
        // to check for density
        if (state && state.density?.value != density) {
            setDensity(state.density.value);
            localStorage.setItem(HL_GRID_DENSITY_KEY, state.density.value);
        }
    }

    function getSpots() {
        // get the spots from the db
        // NOTE: this gets called from the python backend on a timer and when
        // a qso is logged
        setBackdropOpen(true);
        const spots = window.pywebview.api.get_spots()
        spots.then((r: string) => {
            const x = JSON.parse(r);
            setSpots(x);
            setBackdropOpen(false);
        });
    }

    function hideSpot(spotId: number, isHidden: boolean): React.MouseEventHandler<HTMLButtonElement> | undefined {
        console.log(spotId);

        if (window.pywebview.api !== undefined) {

            // eslint-disable-next-line @typescript-eslint/no-explicit-any
            let p: any;

            if (isHidden)
                p = window.pywebview.api.hidden_spots.unhide_spot(spotId);
            else
                p = window.pywebview.api.hidden_spots.hide_spot(spotId);
            p.then((r: string) => {
                const x = checkApiResponse2(r, addMessage);

                if (x.success) {
                    getSpots();
                }
            });
        }
        return;
    }

    function getVisIcon(is_hidden: boolean) {
        if (is_hidden)
            return <VisibilityOffIcon />
        else
            return <VisibilityIcon />
    };

    // add the actions column here so we can have a callback func
    columns.push(
        {
            field: 'actions', width: 80, type: 'actions', cellClassName: "actions-cell",
            getActions: (params) => {
                return [
                    <GridActionsCellItem key='action-hide' icon={getVisIcon(params.row.is_hidden)} onClick={() => hideSpot(params.row.spotId, params.row.is_hidden)} label='Hide' />
                ]
            }
        }
    );


    function setWorking() {
        // get the spots from the python backend
        // show the spinner to keep user from interacting with spots that wont
        // update.
        setBackdropOpen(true);
    }

    // when [spots] are set, update regions
    React.useEffect(() => {
        // the backend will parse out the regions for pota and sota (US, CA, W7)
        // and we will just set the available regions directly in the context.
        // however, we still parse the current spots and pull out the
        // location specifier (US-GA, CA-ON) for POTA spots only

        if (contextData.locationFilter === "")
            contextData.locations = [];

        if (window.pywebview === undefined) {
            return;
        }

        const p = window.pywebview.api.get_seen_regions();
        p.then((x: string) => {
            const json = checkApiResponse2(x, addMessage);
            if (json.success) {
                contextData.regions = json.seen_regions;
                contextData.regions.sort();
                setData(contextData);
            }
        });

        // console.log(spots);
        spots.map((spot) => {
            // random white screen. one time there was a null dereference here
            // turning the hunterlog screen white
            if (spot === null)
                return;
            if (spot.spot_source == 'POTA') {
                const location = spot.locationDesc.substring(0, 5);
                if (!contextData.locations.includes(location))
                    contextData.locations.push(location);
            }
        });
        contextData.locations.sort();
    }, [spots]);

    React.useEffect(() => {
        if (window.pywebview !== undefined && window.pywebview.api !== null)
            initSpots();
        else
            window.addEventListener('pywebviewready', initSpots);

        function initSpots() {
            if (!window.pywebview.state) {
                window.pywebview.state = {}
            }

            // first run thru do this:
            getSpots();

            window.pywebview.state.getSpots = getSpots;
            window.pywebview.state.setWorking = setWorking;
        }

        try {
            const j = window.localStorage.getItem("SORT_MODEL") || '';
            const sm = JSON.parse(j) as GridSortModel;
            setSortModel(sm);
        } catch {
            console.log("ignored error loading sortmodel. using default");
        }

        try {
            const j = window.localStorage.getItem("PAGE_MODEL") || '';
            const pm = JSON.parse(j) as GridPaginationModel;
            console.log(`pagemodel ${j} ${pm}`)
            setPaginationModel(pm);
        } catch {
            console.log("ignored error loading pagination model. using default");
        }
    }, []);

    React.useEffect(() => {
        // get the spots from the db
        if (window.pywebview !== undefined) {
            getSpots();
        }
    },
        [contextData.bandFilter, contextData.regionFilter,
        contextData.qrtFilter, contextData.locationFilter,
        contextData.huntedFilter, contextData.onlyNewFilter,
        contextData.continentFilter, contextData.showHiddenFilter,
        contextData.modeFilter]
    );

    // return the correct PK id for our rows
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    function getRowId(row: { spotId: any; }) {
        return row.spotId;
    }

    // const setStateForRowClick = React.useCallback((clickedRows: SpotRow) => {
    //     //const lastRow = clickedRows[clickedRows.length - 1];
    //     const lastRow = clickedRows;

    //     // setting spotId in ctx is connected to HandleSpotRowClick
    //     const newCtxData = { ...contextData };

    //     if (lastRow.spotId != newCtxData.spotId) {
    //         console.log("setStateForRowClick", lastRow.spotId, newCtxData.spotId);
    //         newCtxData.spotId = lastRow.spotId;
    //     }

    //     // console.log('setting spot to ' + params.row.spotId);
    //     setData(newCtxData);

    //     // Also update visual selection to highlight the clicked row
    //     setRowSelectionModel([lastRow.spotId]);
    // }, [contextData]);


    // const handleRowClick = (params: GridRowParams<SpotRow>) => {
    //     // if (rowSelectionModel[0] != params.row.spotId) {
    //     console.log('test push', params.row.spotId, params.row.activator);
    //     const p = params.row;
    //     setStateForRowClick(p);
    //     // }
    // };

    const testNewRowClick = React.useCallback((params: GridRowParams<SpotRow>) => {
        // console.log('test new rowclick', contextData, params);
        const newId = params.row.spotId;

        setData({ ...contextData, loadingQsoData: true });


        const p = window.pywebview.api.fetch_spot_data(newId, params.row.activator)
        p.then((resp: string) => {
            const json = checkApiResponse2(resp, addMessage);

            if (json.success) {
                const newCtxData = { ...contextData };

                // console.log('newId wtf', newId);
                newCtxData.spotId = newId;

                const qso_json = json.qso;
                const park_json = json.park;
                const other_ops = json.other_ops;
                const nfers = json.nfers;

                // console.log('others and nfers', other_ops, nfers);

                const qso_resp = checkApiResponse2(qso_json, addMessage);
                const park_resp = checkApiResponse2(park_json, addMessage);

                if (qso_resp.success) {
                    const q = JSON.parse(qso_resp.qso) as Qso;
                    newCtxData.qso = q;
                }
                if (park_resp.success) {
                    const p = JSON.parse(park_resp.park_data) as Park;
                    newCtxData.park = p;
                    newCtxData.summit = null;
                }
                // console.log('JSON.parsed', qso_resp, park_resp);

                newCtxData.otherOperators = other_ops ?? '';
                newCtxData.otherParks = nfers ?? '';
                newCtxData.loadingQsoData = false;

                setData(newCtxData);
            }
        });
    }, [contextData]);

    // const debouncedRowClick = React.useCallback(debounce(handleRowClick, 1000, { trailing: true }), [contextData]);

    function setSortModelAndSave(newModel: GridSortModel) {
        setSortModel(newModel);
        window.localStorage.setItem("SORT_MODEL", JSON.stringify(newModel));
    }

    function setPaginationModelAndSave(newModel: GridPaginationModel) {
        setPaginationModel(newModel);
        window.localStorage.setItem("PAGE_MODEL", JSON.stringify(newModel));
    }

    function getClassName(params: GridRowClassNameParams<SpotRow>) {
        const highlightNewStr = window.localStorage.getItem("HIGHLIGHT_NEW_REF") || '1';
        const highlightNew = parseInt(highlightNewStr);

        if (params.row.is_qrt || params.row.is_hidden)
            return 'spotviewer-row-qrt';
        else if (params.row.park_hunts === 0 && highlightNew)
            return 'spotviewer-row-new';
        else if (params.row.hunted)
            return 'spotviewer-row-hunted';
        else
            return 'spotviewer-row';
    };

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    function handleColumnVisibilityChange(model: GridColumnVisibilityModel, details: GridCallbackDetails<any>): void {
        setColumnVisibilityModel(model);
        localStorage.setItem(HL_COL_VISIBILITY_KEY, JSON.stringify(model));
    }

    return (
        <div className='spots-container'>
            <Backdrop
                sx={{ color: '#fff', zIndex: 1500 }}
                open={backdropOpen}
            >
                <CircularProgress color="inherit" />
            </Backdrop>

            <DataGrid
                rows={spots}
                sx={(theme) => {
                    const pulse = keyframes`
                        0% {
                            background-color: ${theme.palette.newRefRowBg.main};
                        }
                        50% {
                            background-color: ${theme.palette.newRefRowBgHighlight.main};
                        }
                        100% {
                            background-color: ${theme.palette.newRefRowBg.main};
                        }
                    `;

                    return {
                        "& .Mui-selected.spotviewer-row-new": {
                            backgroundColor: (theme) => `${alpha(theme.palette.primary.main, 0.5)} !important`,
                        },
                        '& .Mui-selected': {
                            color: 'alert.main',
                            backgroundColor: (theme) => `${alpha(theme.palette.primary.main, 0.5)} !important`,
                        },
                        '& .spotviewer-row-new': {
                            backgroundColor: `${theme.palette.newRefRowBg.main}`,
                            animation: `${pulse} 5s 1s 2`
                        }
                    };
                }}
                slots={{ toolbar: CustomToolbar }}
                columns={columns}
                getRowId={getRowId}
                initialState={{
                    pagination: {
                        paginationModel: pageModel,
                    },
                }}
                pageSizeOptions={[5, 10, 25, 100]}
                //onRowClick={debouncedRowClick}
                onRowClick={testNewRowClick}
                sortModel={sortModel}
                paginationModel={pageModel}
                density={density}
                onStateChange={handleStateChange}
                onSortModelChange={(e) => setSortModelAndSave(e)}
                onPaginationModelChange={(e) => setPaginationModelAndSave(e)}
                getRowClassName={getClassName}
                rowSelectionModel={rowSelectionModel}
                onRowSelectionModelChange={(newSelection) => setRowSelectionModel(newSelection)}
                columnVisibilityModel={columnVisibilityModel}
                onColumnVisibilityModelChange={handleColumnVisibilityChange}
            />
        </div>
    );
}
