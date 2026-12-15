import { Box, Button, Divider, LinearProgress, MenuItem, Select, Stack, Typography } from "@mui/material";
import HlModal2 from "../../../Common/HlModal";
import React from "react";
import { checkApiResponse2 } from "../../../Utilities/util";
import { useMessageQueue } from "../../../MessageContext";

export interface DebugToolsModalProps {
    isOpen: boolean;
    onClose: () => void;
}

export default function DebugToolsModal({ isOpen, onClose }: DebugToolsModalProps) {
    const { addMessage } = useMessageQueue();
    const [isWorking, setIsWorking] = React.useState(false);

    // python log levels:
    // 0 = notset
    // 10 = debug
    // 20 = info
    // 30 = warning
    // 40 = error
    const [logLevel, setLogLevel] = React.useState<number>(0);

    function handleExportQsosClick() {
        if (window.pywebview) {
            setIsWorking(true);

            const x = window.pywebview.api.extras.export_qsos();

            x.then((r: string) => {
                const x = checkApiResponse2(r, addMessage);
                setIsWorking(false);
                if (!x.success) {
                    console.log("export qsos failed");
                }
            });
        }
    }

    function handleExportParkData() {
        if (window.pywebview) {
            setIsWorking(true);

            const x = window.pywebview.api.extras.export_park_data();
            x.then((r: string) => {
                const x = checkApiResponse2(r, addMessage);
                setIsWorking(false);
                if (!x.success) {
                    console.log("export park data failed");
                }
            });
        }
    }

    function handleImportParkData() {
        if (window.pywebview) {
            setIsWorking(true);

            const x = window.pywebview.api.extras.import_park_data();
            x.then((r: string) => {
                const x = checkApiResponse2(r, addMessage);
                setIsWorking(false);
                if (!x.success) {
                    console.log("import park data failed");
                }
            });
        }
    }

    function handleLoggingLevelChange(val: number) {
        setLogLevel(val);

        if (window.pywebview) {
            let x = '';
            if (val === 10)
                x = 'DEBUG';
            else if (val === 20)
                x = 'INFO';
            else if (val === 30)
                x = 'WARNING';
            else if (val === 40)
                x = 'ERROR';
            const p = window.pywebview.api.extras.set_logging_level(x);
            p.then((resp: string) => {
                const j = checkApiResponse2(resp, addMessage);
                console.log('set_logging_level', j);
            })
        }
    }

    function initState() {
        const x = window.pywebview.api.extras.get_logging_level();
        x.then((x: string) => {
            const resp = checkApiResponse2(x, addMessage);
            if (resp.success) {

                const level = Number(resp.log_level);
                setLogLevel(level);
            }
        });

    }
    React.useEffect(() => {
        if (window.pywebview !== undefined && window.pywebview.api !== null) {
            initState();
        }
        else {
            window.addEventListener('pywebviewready', initState);
        }
    }, []);

    return (
        <HlModal2
            isOpen={isOpen}
            onClose={onClose}
            title='Debug Tools and Helpers'
            id='debug-tools-modal'
            contentStyle={{ width: 800 }}>

            <Divider>Debug Log Level</Divider>
            <Typography variant="body2">
                Select this to reduce amount of text that gets logged to the index.log file.
                DEBUG has the most detailed info and is most useful for fixing issues but also
                takes up the most space.
            </Typography>
            <Typography variant="caption">
                HL is configured to use no more than 10 MB for log files.
            </Typography>
            <Select
                value={logLevel}
                label="Logger Type"
                onChange={(e) => {
                    handleLoggingLevelChange(Number(e.target.value));
                }}>
                <MenuItem value={10}>DEBUG</MenuItem>
                <MenuItem value={20}>INFO</MenuItem>
                <MenuItem value={30}>WARNING</MenuItem>
                <MenuItem value={40}>ERROR</MenuItem>
            </Select>

            <Divider>Backup Park Info</Divider>
            <Typography variant="body2">
                Select to backup the parks table in the database. Hunterlog slowly
                builds up this table over time. It also contains the number of times
                the park/reference has been hunted.
            </Typography>
            <Stack direction={'row'} spacing={1}>
                <Button fullWidth variant='outlined' onClick={handleExportParkData}>Export</Button>
                <Button fullWidth variant='outlined' onClick={handleImportParkData}>Import</Button>
            </Stack>

            <Divider>Export QSOs to ADIF</Divider>
            <Typography variant="body2">
                Export the QSOs logged via Hunterlog into an adif file.
            </Typography>
            <Stack direction={'row'} spacing={1}>
                <Button fullWidth variant='outlined' onClick={handleExportQsosClick}>Export</Button>
            </Stack>

            {isWorking && (
                <Box sx={{ width: '50vw' }}>
                    <LinearProgress />
                </Box>
            )}

            <Divider>Testing tools</Divider>
            <Typography variant="body2">
                Random front end testing tools
            </Typography>
            <Select
                value={0}
                label="Surprises"
                onChange={(e) => {
                    const val = e.target.value.toString();
                    addMessage({
                        id: 0,
                        message: `This is a ${val} Alert popup`,
                        type: 1,
                        color: val
                    });
                }}>
                <MenuItem value={'success'}>Success</MenuItem>
                <MenuItem value={'info'}>Info</MenuItem>
                <MenuItem value={'warning'}>Warning</MenuItem>
                <MenuItem value={'error'}>Error</MenuItem>
            </Select>

            <Stack direction={'row'} spacing={1} sx={{ 'align-items': 'stretch', 'justify-content': 'space-evenly' }} useFlexGap>
                <Button fullWidth variant='contained' onClick={onClose}>Close</Button>
            </Stack>
        </HlModal2>
    );
}