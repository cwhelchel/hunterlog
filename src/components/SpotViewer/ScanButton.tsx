import * as React from 'react';
import Button from '@mui/material/Button';
import { useGridApiContext, gridFilteredSortedRowIdsSelector, useGridSelector, GridRowId } from '@mui/x-data-grid';
import { checkApiResponse2, showWarningToast } from '../Utilities/util'
import { useAppContext } from '../AppContext';
import PlayCircleOutlineIcon from '@mui/icons-material/PlayCircleOutline';
import LoopIcon from '@mui/icons-material/Loop';
import { styled, keyframes } from '@mui/system';
import { useMessageQueue } from '../MessageContext';
import { Box, Tooltip } from '@mui/material';

export default function ScanButton() {
    const apiRef = useGridApiContext();
    const filteredIds = useGridSelector(apiRef, gridFilteredSortedRowIdsSelector);
    const { contextData, setLastQsyBtnId } = useAppContext();
    const { addMessage } = useMessageQueue();
    const [isScanning, setIsScanning] = React.useState(false);
    const [firstError, setFirstError] = React.useState(true);
    const [scanIndex, setScanIndex] = React.useState(0);
    const pttRef = React.useRef<ReturnType<typeof setInterval> | null>();

    const [waitTime, setWaitTime] = React.useState(5000); // 5 * 1000
    const [skipModes, setSkipModes] = React.useState(['']);


    React.useEffect(() => {
        if (window.pywebview !== undefined && window.pywebview.api !== null)
            initCfg();
        else
            window.addEventListener('pywebviewready', initCfg);

        function initCfg() {
            const x = window.pywebview.api.get_user_config_val('scan_wait_time');
            x.then(async (r: string) => {
                const x = checkApiResponse2(r, addMessage);
                if (x.success) {
                    const swt: number = x.val;
                    setWaitTime(swt * 1000);
                }
            });

            const y = window.pywebview.api.get_user_config_val('scan_skip_modes');
            y.then(async (r: string) => {
                const x = checkApiResponse2(r, addMessage);
                if (x.success) {
                    const modesStr = x.val;
                    const skipModesStr = modesStr || '';
                    const temp = skipModesStr.toUpperCase().split(',');
                    setSkipModes(temp);
                }
            });
        };
    }, []);


    React.useEffect(() => {
        console.log("isScanning state changed to:", isScanning);
    }, [isScanning]);

    React.useEffect(() => {
        let scanInterval: number;

        if (isScanning) {
            console.log('scan_wait_time', waitTime);

            // Fast PTT check every 250ms
            pttRef.current = setInterval(async () => {
                if (window.pywebview?.api) {
                    try {
                        const pttResp = await window.pywebview.api.cat.get_ptt();
                        const json = checkApiResponse2(pttResp, addMessage);
                        // console.log("PTT check - success:", json.success, "ptt value:", json.ptt, "type:", typeof json.ptt);
                        // loose equality check or string conversion to handle int/string return
                        if (json.success && String(json.ptt) !== '0') {
                            console.log("Stopping scan due to PTT: ", json.ptt);
                            setIsScanning(false);
                            return;
                        } else if (!json.success) {
                            const not_implemented = json.not_implemented;
                            if (not_implemented) {
                                // stop this as we dont need it
                                console.log("PTT detection not available. Stop scanning manually.");
                                console.log('clearing interval', pttRef.current);
                                clearInterval(pttRef.current as number);
                                if (firstError) {
                                    showWarningToast('PTT detection not available. Stop scanning manually.', addMessage);
                                    setFirstError(false);
                                }
                            }
                        }

                    } catch (e) {
                        console.error("Error checking PTT", e);
                    }
                }
            }, 250); // Check PTT every 250ms

            // Scan interval to move to next station
            scanInterval = setInterval(async () => {
                // Get next row
                const currentIds = gridFilteredSortedRowIdsSelector(apiRef);
                if (currentIds.length <= 1) {
                    console.log("Stopping scan due to row len: ", currentIds.length);
                    setIsScanning(false);
                    return;
                }

                // remove modes we dont want in scan list
                console.log("skip modes:", skipModes);
                const filteredRows = currentIds.filter(id => {
                    const row = apiRef.current.getRow(id);
                    return !skipModes.includes(row.mode.toUpperCase());
                });
                //console.log("filtered ids:", filteredRows);

                let nextIndex = scanIndex + 1;
                if (nextIndex >= filteredRows.length) {
                    nextIndex = 0;
                }
                setScanIndex(nextIndex);

                const nextId = filteredRows[nextIndex];
                console.log("Scanning to row:", nextIndex, "ID:", nextId);
                goToRowId(nextId);

            }, waitTime);
        }

        return () => {
            clearInterval(scanInterval);
            clearInterval(pttRef.current as number);
        };
    }, [isScanning, scanIndex, waitTime, apiRef]);

    const handleScanClick = () => {
        console.log("handleScanClick - Current isScanning:", isScanning);
        if (isScanning) {
            console.log("Stopping scan");
            setIsScanning(false);
        } else {
            console.log("Starting scan");
            // Start scanning
            const currentIds = gridFilteredSortedRowIdsSelector(apiRef);
            if (currentIds.length > 1) {
                // Start from currently selected if any, else 0
                const selected = apiRef.current.getSelectedRows();
                let startIndex = 0;
                if (selected.size > 0) {
                    const id = selected.keys().next().value;
                    const idx = currentIds.indexOf(id as GridRowId);
                    if (idx !== -1) startIndex = idx;
                }

                setScanIndex(startIndex);
                setIsScanning(true);
                console.log("Scan started, isScanning set to true");
            }
        }
    };

    function goToRowId(nextId: GridRowId) {
        if (nextId) {
            apiRef.current.setRowSelectionModel([nextId]);
            console.log("Set selection model to:", [nextId]);
            const row = apiRef.current.getRow(nextId);
            if (row && window.pywebview?.api) {
                console.log("QSY to:", row.frequency, row.mode);

                // Update qsyButtonId so FreqButton changes color
                const actId = [row.activator, row.frequency, row.mode].join("|");
                const buttonId = actId + '==scan';
                setLastQsyBtnId(buttonId);

                // we no longer trigger via setting spotId. instead try this
                // select row and then trigger the html elements click event
                // (this is miles better)
                apiRef.current.selectRow(nextId, true, true);

                const rowElement = document.querySelector(`.MuiDataGrid-row[data-id="${nextId}"]`);

                if (rowElement) {
                    (rowElement as HTMLElement).click();
                } else {
                    console.warn('Row is not currently rendered in the DOM.');
                }

                window.pywebview.api.cat.qsy_to(row.frequency, row.mode);
            }
        }
    }

    const handleKeyDown = React.useCallback((event: KeyboardEvent) => {
        if (event.ctrlKey && event.key === 'ArrowRight') {
            event.preventDefault();
            handleNextClick();
        } else if (event.ctrlKey && event.key === 'ArrowLeft') {
            event.preventDefault();
            handlePrevClick();
        } else if (event.ctrlKey && event.code === 'Space') {
            event.preventDefault();
            handleScanClick();
        }
    }, [contextData, apiRef, isScanning, scanIndex, waitTime, skipModes]);

    React.useEffect(() => {
        window.addEventListener('keydown', handleKeyDown)
        return () => window.removeEventListener('keydown', handleKeyDown)
    }, [handleKeyDown]);

    function handlePrevClick() {
        const ids = gridFilteredSortedRowIdsSelector(apiRef);
        const startIdx = getStartIdx(ids);
        let prevIdx = startIdx - 1;
        if (prevIdx < 0) {
            prevIdx = ids.length - 1;
        }
        setScanIndex(prevIdx);
        const gotoId = ids[prevIdx];
        goToRowId(gotoId);
    }

    function handleNextClick() {
        const ids = gridFilteredSortedRowIdsSelector(apiRef);
        const startIdx = getStartIdx(ids);
        let nextIndex = startIdx + 1;
        if (nextIndex >= ids.length) {
            nextIndex = 0;
        }
        setScanIndex(nextIndex);
        const gotoId = ids[nextIndex];
        goToRowId(gotoId);
    }

    function getStartIdx(ids: GridRowId[]) {
        const selected = apiRef.current.getSelectedRows();
        let startIdx = 0;
        if (selected.size > 0) {
            const id = selected.keys().next().value;
            const idx = ids.indexOf(id as GridRowId);
            if (idx !== -1)
                startIdx = idx;
            else
                startIdx = scanIndex;
        }
        return startIdx;
    }

    const disabled = filteredIds.length <= 1;

    // 1. Define the keyframes animation
    const spin = keyframes`
        0% {
            transform: rotate(0deg);
        }
        100% {
            transform: rotate(360deg);
    }
    `;

    const SpinningIcon = styled(LoopIcon)({
        animation: `${spin} 2s linear infinite reverse`,
    });

    return (
        <Box display={'flex'} flexDirection={'row'}>
            <Tooltip title={'Prev Spot, Ctrl + left arrow'}>
                <Button
                    sx={{
                        minWidth: 'unset',
                        px: 1
                    }}
                    size='small'
                    onClick={handlePrevClick}
                    color='primary'>
                    &lt;
                </Button>
            </Tooltip>
            <Tooltip title={'Ctrl + Space'}>
                <Button
                    variant="contained"
                    size='small'
                    color={isScanning ? "secondary" : "primary"}
                    onClick={handleScanClick}
                    disabled={disabled}
                    startIcon={isScanning ? <SpinningIcon /> : <PlayCircleOutlineIcon />}
                >
                    {isScanning ? "Stop" : "Scan"}
                </Button>
            </Tooltip>
            <Tooltip title={'Next Spot, Ctrl + right arrow'}>
                <Button
                    sx={{
                        minWidth: 'unset',
                        px: 1
                    }}
                    size='small'
                    onClick={handleNextClick}
                    color='primary'>
                    &gt;
                </Button>
            </Tooltip>
        </Box>
    );
}
