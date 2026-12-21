import { Box, Button, Dialog, DialogActions, DialogContent, DialogContentText, DialogTitle, IconButton, List, ListItem, ListItemText, Stack, Typography } from "@mui/material";
import React from "react";
import { useMessageQueue } from "../../MessageContext";
import { checkApiResponse2 } from "../../Utilities/util";
import DeleteIcon from '@mui/icons-material/DeleteOutlined';
import HlModal2 from "../../Common/HlModal";

export interface PairedDevicesModalProps {
    isOpen: boolean;
    onClose: () => void;
}

interface TokenData {
    //qso_id: number;
    paired_at: string;
    user_agent: string;
    last_seen: string;
}

interface DeviceRecord {
    [token: string]: TokenData;
}

export default function PairedDevicesModal({ isOpen, onClose }: PairedDevicesModalProps) {
    const { addMessage } = useMessageQueue();

    const [devices, setDevices] = React.useState<DeviceRecord>({});
    const [open, setOpen] = React.useState(false);
    const [keyToDelete, setKeyToDelete] = React.useState<string>("");

    const handleConfirm = () => {
        setOpen(false);
        deleteToken(keyToDelete);
        setKeyToDelete("");
    };

    // function initState() {
    //     getDevices();
    // }

    function getDevices() {
        const x = window.pywebview.api.extras.get_paired_devices();
        x.then((x: string) => {
            const resp = checkApiResponse2(x, addMessage);
            if (resp.success) {
                const devs = resp.devices;
                console.log(devs);
                setDevices(devs as DeviceRecord);
            }
        });
    }

    function deleteToken(key: string): void {
        const x = window.pywebview.api.extras.delete_paired_device(key);
        x.then((x: string) => {
            const resp = checkApiResponse2(x, addMessage);
            if (resp.success) {
                getDevices();
            }
        });
    }

    function formatDate(dt: string) {
        const [date, time] = dt.split("T");
        const timeF = time.split(".")[0];

        return `${date} ${timeF} UTC`;
    }

    React.useEffect(() => {
        if (isOpen)
            getDevices();
        else
            setDevices({});
    }, [isOpen]);

    // React.useEffect(() => {
    //     if (window.pywebview !== undefined && window.pywebview.api !== null) {
    //         initState();
    //     }
    //     else {
    //         window.addEventListener('pywebviewready', initState);
    //     }
    // }, []);

    function getDaysAgo(dateInput: Date | string): number {
        const targetDate = typeof dateInput === 'string' ? new Date(dateInput) : dateInput;
        const now = new Date();

        // Difference in milliseconds
        const diffInMs = now.getTime() - targetDate.getTime();

        // Convert milliseconds to days (1000ms * 60s * 60m * 24h)
        const msPerDay = 1000 * 60 * 60 * 24;

        return Math.floor(diffInMs / msPerDay);
    }

    const renderAsAge = (dateInput: string | Date): React.ReactNode => {
        const daysAgo = getDaysAgo(dateInput);

        return (
            <>
                <Typography
                    component="span"
                    variant="body2"
                    sx={{
                        color: daysAgo > 30 ? 'error.main' : 'primary.main',
                        fontWeight: daysAgo > 30 ? 600 : 400,
                    }}
                >
                    {daysAgo === 0 ? 'Today' : `${daysAgo} days ago`}
                </Typography>
            </>
        )
    }

    return (
        <HlModal2
            isOpen={isOpen}
            onClose={onClose}
            title='Mobile Server · Paired devices'
            id='paired-devices-modal'
            contentStyle={{ width: '100%', maxWidth: 800 }}>

            <Typography variant="body2">
                This shows the list of paired devices that have access to the mobile
                web server that Hunterlog spawns for remote access. Delete any of the tokens
                to remove that devices access.
            </Typography>

            <List>
                {Object.entries(devices).map(([key, value]) => (
                    <ListItem
                        key={key}
                        sx={{ flexDirection: 'column', alignItems: 'start' }}
                        secondaryAction={
                            <IconButton aria-label="delete" onClick={() => {
                                setOpen(true);
                                setKeyToDelete(key);
                            }}>
                                <DeleteIcon />
                            </IconButton>
                        }>
                        <ListItemText primary={key} secondary={value.user_agent} />
                        <Box flexDirection={'row'}>
                            <Typography variant="subtitle2">Last seen on: {formatDate(value.last_seen)}</Typography>
                            {renderAsAge(value.last_seen)}
                        </Box>
                        <Typography variant="subtitle2">Paired on: {formatDate(value.paired_at)}</Typography>
                    </ListItem>
                ))}
            </List>

            <Stack direction={'row'} spacing={1} sx={{ 'align-items': 'stretch', 'justify-content': 'space-evenly' }} useFlexGap>
                <Button fullWidth variant='contained' onClick={onClose}>Close</Button>
            </Stack>

            <Dialog
                open={open}
                onClose={() => setOpen(false)}
                aria-labelledby="confirm-dialog-title"
                aria-describedby="confirm-dialog-description"
            >
                <DialogTitle id="confirm-dialog-title">
                    Delete this item?
                </DialogTitle>
                <DialogContent>
                    <DialogContentText id="confirm-dialog-description">
                        This action cannot be undone. Are you sure you want to proceed?
                    </DialogContentText>
                </DialogContent>
                <DialogActions>
                    <Button onClick={() => setOpen(false)}>Cancel</Button>
                    <Button onClick={handleConfirm} color="error" variant="contained" autoFocus>
                        Delete
                    </Button>
                </DialogActions>
            </Dialog>
        </HlModal2>


    );
}