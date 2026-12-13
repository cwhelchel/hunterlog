import * as React from 'react';

import Tooltip from '@mui/material/Tooltip';
import { ActivatorData } from '../../@types/ActivatorTypes';
import Badge from '@mui/material/Badge';
import { checkApiResponse2 } from '../Utilities/util';
import { useMessageQueue } from '../MessageContext';

declare interface ICallToolTipProps {
    callsign: string,
    op_hunts: number
}

export default function CallToolTip(props: ICallToolTipProps) {
    const [name, setName] = React.useState('');
    const {addMessage} = useMessageQueue();

    React.useEffect(() => {
        if (window.pywebview !== undefined)
            getActivatorData()
    }, []);

    function getActivatorData() {
        const x = window.pywebview.api.get_activator_stats(props.callsign);

        x.then((r: string) => {
            if (r == null) return;
            const res = checkApiResponse2(r, addMessage);
            const x = JSON.parse(res.activator) as ActivatorData;
            setName(x.name)
        });
    }

    return (

        <Tooltip title={name}>
            <Badge
                badgeContent={props.op_hunts}
                color="secondary"
                anchorOrigin={{
                    vertical: 'top',
                    horizontal: 'left',
                }}>

                <span id="activatorText">{props.callsign}</span>
            </Badge>
        </Tooltip>
    );
}