import * as React from 'react';
import { Button, SxProps, Theme } from '@mui/material';
import { checkApiResponse2 } from '../Utilities/util';
import { useAppContext } from '../AppContext';
import { useMessageQueue } from '../MessageContext';

import debounce from 'lodash/debounce';

// Update the Button's color options to include an alert option
declare module '@mui/material/Button' {
    interface ButtonPropsColorOverrides {
        alert: true;
    }
}


type ButtonVariants = "text" | "outlined" | "contained"
type ButtonSize = "small" | "medium" | "large"
type ColorVariants = 'inherit' | 'primary' | 'secondary' | 'success' | 'error' | 'info' | 'warning' | 'alert'

interface IFreqButtonProps {
    activator: string,
    frequency: string,
    mode: string,
    buttonVariant?: ButtonVariants,
    buttonSize?: ButtonSize,
    displayText?: string,
    widthSx?: string,
    color?: ColorVariants,
    sx?: SxProps<Theme>;
};


export default function FreqButton(props: IFreqButtonProps) {
    const { qsyButtonId, setLastQsyBtnId } = useAppContext();
    const { addMessage } = useMessageQueue();
    const [buttonColor, setButtonColor] = React.useState<ColorVariants | undefined>(undefined);

    const actId = [props.activator, props.frequency, props.mode].join("|");
    const id = actId + '==' + React.useId();

    // Protect the debounced function from being recreated on re-renders
    const debouncedOnClick = React.useCallback(
        debounce((e: string, m: string, id: string) => {
            console.log("js qsy to...");
            console.log(`param ${e} ${m}`);
            const p = window.pywebview.api.cat.qsy_to(e, m);
            p.then((resp: string) => {
                checkApiResponse2(resp, addMessage);
                setLastQsyBtnId(id);
            });
        }, 250),
        [] // Empty dependency array ensures it's created only once
    );

    function onClick(e: string, m: string, id: string) {
        debouncedOnClick(e, m, id);
    };

    function checkQsyId(btnId: string): boolean {
        const x = btnId.split('==');
        const actId = x[0];
        const y = actId.split('|');

        return (
            y[0] === props.activator &&
            y[1] === props.frequency &&
            y[2] === props.mode
        );
    }

    React.useEffect(() => {
        if (checkQsyId(qsyButtonId)) {
            setButtonColor('alert');
        } else {
            setButtonColor('primary');
        }
    }, [qsyButtonId]);

    React.useEffect(() => {
        if (checkQsyId(qsyButtonId)) {
            setButtonColor('alert');
        } else {
            setButtonColor(props.color ?? 'primary');
        }
    }, []);

    return (
        <Button
            id={id}
            sx={[
                {
                    width: props.widthSx ?? '100px',
                    height: 'fit-con>tent',
                },
                // load in passed in sx props
                ...(Array.isArray(props.sx) ? props.sx : [props.sx])
            ]}
            variant={props.buttonVariant ?? 'contained'}
            size={props.buttonSize ?? 'medium'}
            color={buttonColor}
            onClick={(event: React.MouseEvent<HTMLButtonElement, MouseEvent>) => {
                // console.log(event.currentTarget.id);
                // bevent.stopPropagation();
                const x = event.currentTarget.id;
                // console.log(event.currentTarget.className);
                onClick(props.frequency, props.mode, x);
            }
            }>
            {props.displayText === undefined ? props.frequency : props.displayText}
        </Button>
    );
}